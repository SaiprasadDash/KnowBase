
package com.enterprise.rag.service;

import com.enterprise.rag.dto.AnswerGenerationResponseDTO;
import com.enterprise.rag.dto.ChatMessageResponseDTO;
import com.enterprise.rag.dto.MessageCitationResponseDTO;
import com.enterprise.rag.dto.SendChatMessageRequestDTO;
import com.enterprise.rag.entity.ChatMessage;
import com.enterprise.rag.entity.ChatSession;
import com.enterprise.rag.entity.MessageCitation;
import com.enterprise.rag.entity.User;
import com.enterprise.rag.repository.ChatMessageRepository;
import com.enterprise.rag.repository.ChatSessionRepository;
import com.enterprise.rag.repository.MessageCitationRepository;
import com.enterprise.rag.repository.UserRepository;
import com.enterprise.rag.dto.ConversationMessageDTO;
import jakarta.persistence.EntityManager;
import jakarta.persistence.EntityNotFoundException;
import jakarta.persistence.PersistenceContext;
import lombok.RequiredArgsConstructor;


import org.springframework.dao.EmptyResultDataAccessException;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

@Service
@RequiredArgsConstructor
@Transactional
public class ChatMessageService {

    @PersistenceContext
    private EntityManager entityManager;

    private final ChatMessageRepository chatMessageRepository;
    private final ChatSessionRepository chatSessionRepository;
    private final MessageCitationRepository messageCitationRepository;
    private final UserRepository userRepository;
    private final AnswerGenerationService answerGenerationService;
    private final JdbcTemplate jdbcTemplate;

    public ChatMessageResponseDTO sendMessage(
            UUID sessionId,
            SendChatMessageRequestDTO request) {

        User user = getAuthenticatedUser();

        ChatSession session = findOwnedSession(sessionId, user);

        if (!"ACTIVE".equals(session.getStatus())) {
            throw new IllegalStateException("Chat session is not active");
        }

        // 1. Retrieve previous conversation history before saving the current message.
        List<ChatMessage> previousMessages =
                chatMessageRepository
                        .findTop10BySessionIdOrderByCreatedAtDesc(sessionId);

        List<ConversationMessageDTO> conversationHistory = new ArrayList<>();

        for (ChatMessage message : previousMessages) {

            if ("USER".equals(message.getRole())
                    || "ASSISTANT".equals(message.getRole())) {

                conversationHistory.add(
                        new ConversationMessageDTO(
                                message.getRole(),
                                message.getContent()
                        )
                );
            }
        }

        // Database returns newest first; AI needs chronological order.
        java.util.Collections.reverse(conversationHistory);

        // 2. Save the current user's message.
        ChatMessage userMessage = new ChatMessage();
        userMessage.setSessionId(sessionId);
        userMessage.setRole("USER");
        userMessage.setContent(request.content());

        chatMessageRepository.save(userMessage);

        // 2. Generate an answer using the existing RAG pipeline.
        AnswerGenerationResponseDTO answer =
                answerGenerationService.generateAnswer(
                        request.content(),
                        request.topK(),
                        request.candidateLimit(),
                        request.chunkType(),
                        conversationHistory
                );

        // 3. Save the assistant's response and LLM metadata.
        ChatMessage assistantMessage = new ChatMessage();
        assistantMessage.setSessionId(sessionId);
        assistantMessage.setRole("ASSISTANT");
        assistantMessage.setContent(answer.answer());

        assistantMessage.setModelName(answer.modelName());
        assistantMessage.setPromptTokens(answer.promptTokens());
        assistantMessage.setCompletionTokens(answer.completionTokens());
        assistantMessage.setLatencyMs(answer.latencyMs());

        ChatMessage savedAssistant =
                chatMessageRepository.saveAndFlush(assistantMessage);

        entityManager.refresh(savedAssistant);

        // 4. Persist citations.
        saveCitations(savedAssistant.getId(), answer.citations());

        // 5. Return the saved assistant message with citations.
        return mapToResponse(savedAssistant);
    }

    @Transactional(readOnly = true)
    public List<ChatMessageResponseDTO> getMessages(UUID sessionId) {

        User user = getAuthenticatedUser();

        findOwnedSession(sessionId, user);

        return chatMessageRepository
                .findAllBySessionIdOrderByCreatedAtAsc(sessionId)
                .stream()
                .map(this::mapToResponse)
                .toList();
    }

    private void saveCitations(
            UUID messageId,
            List<AnswerGenerationResponseDTO.AnswerCitationDTO> citations) {

        if (citations == null || citations.isEmpty()) {
            return;
        }

        for (AnswerGenerationResponseDTO.AnswerCitationDTO citation : citations) {

            if (citation.documents() == null) {
                continue;
            }

            Integer citationNumber = parseCitationNumber(citation.sourceId());

            for (AnswerGenerationResponseDTO.CitationDocumentDTO document
                    : citation.documents()) {

                if (document.versionId() == null
                        || document.chunkIndex() == null) {
                    continue;
                }

                UUID chunkId = findDocumentChunkId(
                        document.versionId(),
                        document.chunkIndex()
                );

                if (chunkId == null) {
                    continue;
                }

                // Avoid duplicate message_id + chunk_id records.
                boolean alreadyExists =
                        messageCitationRepository
                                .existsByMessageIdAndChunkId(messageId, chunkId);

                if (alreadyExists) {
                    continue;
                }

                MessageCitation messageCitation = new MessageCitation();
                messageCitation.setMessageId(messageId);
                messageCitation.setChunkId(chunkId);
                messageCitation.setCitationNumber(citationNumber);
                messageCitation.setPageNumber(document.pageNumber());

                messageCitation.setQuotedText(citation.quotedText());
                messageCitation.setRelevanceScore(citation.relevanceScore());

                messageCitationRepository.saveAndFlush(messageCitation);
            }
        }
    }

    private UUID findDocumentChunkId(UUID versionId, Integer chunkIndex) {
        try {
            return jdbcTemplate.queryForObject(
                    """
                    SELECT id
                    FROM document_version_chunks
                    WHERE document_version_id = ?
                      AND chunk_index = ?
                    """,
                    UUID.class,
                    versionId,
                    chunkIndex
            );
        } catch (EmptyResultDataAccessException exception) {
            return null;
        }
    }

    private Integer parseCitationNumber(String sourceId) {

        if (sourceId == null || sourceId.length() < 2) {
            return null;
        }

        try {
            return Integer.parseInt(sourceId.substring(1));
        } catch (NumberFormatException exception) {
            return null;
        }
    }

    private ChatMessageResponseDTO mapToResponse(ChatMessage message) {

        List<MessageCitationResponseDTO> citations =
                getMessageCitations(message.getId());

        return new ChatMessageResponseDTO(
                message.getId(),
                message.getRole(),
                message.getContent(),
                message.getModelName(),
                message.getPromptTokens(),
                message.getCompletionTokens(),
                message.getLatencyMs(),
                message.getCreatedAt(),
                citations
        );
    }

    private List<MessageCitationResponseDTO> getMessageCitations(UUID messageId) {

        return jdbcTemplate.query(
                """
                    SELECT
                        mc.id,
                        mc.citation_number,
                        mc.chunk_id,
                        d.title AS document_title,
                        d.file_name,
                        dvc.chunk_index,
                        mc.page_number,
                        mc.quoted_text,
                        mc.relevance_score
                    FROM message_citations mc
                    JOIN document_version_chunks dvc
                        ON dvc.id = mc.chunk_id
                    JOIN document_versions dv
                        ON dv.id = dvc.document_version_id
                    JOIN documents d
                        ON d.id = dv.document_id
                    WHERE mc.message_id = ?
                    ORDER BY mc.citation_number
                """,
                (rs, rowNum) -> new MessageCitationResponseDTO(
                        rs.getObject("id", UUID.class),
                        rs.getObject("citation_number", Integer.class),
                        rs.getObject("chunk_id", UUID.class),
                        rs.getString("document_title"),
                        rs.getString("file_name"),
                        rs.getObject("chunk_index", Integer.class),
                        rs.getObject("page_number", Integer.class),
                        rs.getString("quoted_text"),
                        rs.getObject("relevance_score", Double.class)
                ),
                messageId
        );
    }

    private ChatSession findOwnedSession(UUID sessionId, User user) {

        return chatSessionRepository
                .findByIdAndTenantIdAndUserId(
                        sessionId,
                        user.getTenantId(),
                        user.getId()
                )
                .orElseThrow(() ->
                        new EntityNotFoundException("Chat session not found"));
    }

    private User getAuthenticatedUser() {

        Authentication authentication =
                SecurityContextHolder.getContext().getAuthentication();

        if (authentication == null
                || !authentication.isAuthenticated()
                || authentication.getName() == null) {
            throw new AccessDeniedException("User is not authenticated");
        }

        User user = userRepository.findByEmail(authentication.getName())
                .orElseThrow(() ->
                        new EntityNotFoundException("Authenticated user not found"));

        if (!Boolean.TRUE.equals(user.getActive())) {
            throw new AccessDeniedException("User account is inactive");
        }

        return user;
    }
}
