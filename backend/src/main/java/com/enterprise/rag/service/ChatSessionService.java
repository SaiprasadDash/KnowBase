
package com.enterprise.rag.service;

import com.enterprise.rag.dto.ChatSessionResponseDTO;
import com.enterprise.rag.dto.CreateChatRequestDTO;
import com.enterprise.rag.entity.ChatSession;
import com.enterprise.rag.entity.User;
import com.enterprise.rag.repository.ChatSessionRepository;
import com.enterprise.rag.repository.UserRepository;

import jakarta.persistence.EntityNotFoundException;

import lombok.RequiredArgsConstructor;

import org.springframework.security.access.AccessDeniedException;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.UUID;

@Service
@RequiredArgsConstructor
@Transactional
public class ChatSessionService {

    private final ChatSessionRepository chatSessionRepository;
    private final UserRepository userRepository;

    // Create a new chat session
    public ChatSessionResponseDTO createSession(
            CreateChatRequestDTO request) {

        User user = getAuthenticatedUser();

        ChatSession session = new ChatSession();

        session.setTenantId(user.getTenantId());
        session.setUserId(user.getId());
        session.setTitle(request.title());
        session.setStatus("ACTIVE");

        ChatSession savedSession =
                chatSessionRepository.save(session);

        return mapToResponse(savedSession);
    }

    // Get all chat sessions belonging to the logged-in user
    @Transactional(readOnly = true)
    public List<ChatSessionResponseDTO> getUserSessions() {

        User user = getAuthenticatedUser();

        return chatSessionRepository
                .findAllByTenantIdAndUserIdOrderByUpdatedAtDesc(
                        user.getTenantId(),
                        user.getId()
                )
                .stream()
                .map(this::mapToResponse)
                .toList();
    }

    // Get one chat session belonging to the logged-in user
    @Transactional(readOnly = true)
    public ChatSessionResponseDTO getSession(UUID sessionId) {

        User user = getAuthenticatedUser();

        ChatSession session = findOwnedSession(
                sessionId,
                user
        );

        return mapToResponse(session);
    }

    // Close a chat session without deleting its messages
    public ChatSessionResponseDTO closeSession(UUID sessionId) {

        User user = getAuthenticatedUser();

        ChatSession session = findOwnedSession(
                sessionId,
                user
        );

        session.setStatus("CLOSED");

        ChatSession updatedSession =
                chatSessionRepository.save(session);

        return mapToResponse(updatedSession);
    }

    // Verify that the session belongs to the current user and tenant
    private ChatSession findOwnedSession(
            UUID sessionId,
            User user) {

        return chatSessionRepository
                .findByIdAndTenantIdAndUserId(
                        sessionId,
                        user.getTenantId(),
                        user.getId()
                )
                .orElseThrow(() ->
                        new EntityNotFoundException(
                                "Chat session not found"
                        )
                );
    }

    // Get currently authenticated user
    private User getAuthenticatedUser() {

        Authentication authentication =
                SecurityContextHolder
                        .getContext()
                        .getAuthentication();

        if (authentication == null
                || !authentication.isAuthenticated()
                || authentication.getName() == null) {

            throw new AccessDeniedException(
                    "User is not authenticated"
            );
        }

        return userRepository
                .findByEmail(authentication.getName())
                .orElseThrow(() ->
                        new EntityNotFoundException(
                                "Authenticated user not found"
                        )
                );
    }

    public void deleteSession(UUID sessionId) {

        User user = getAuthenticatedUser();

        ChatSession session = findOwnedSession(sessionId, user);

        chatSessionRepository.delete(session);
    }

    // Convert entity into response DTO
    private ChatSessionResponseDTO mapToResponse(
            ChatSession session) {

        return new ChatSessionResponseDTO(
                session.getId(),
                session.getTitle(),
                session.getStatus(),
                session.getCreatedAt(),
                session.getUpdatedAt()
        );
    }
}
