package com.enterprise.rag.service;

import com.enterprise.rag.client.AnswerGenerationClient;
import com.enterprise.rag.dto.AnswerGenerationRequestDTO;
import com.enterprise.rag.dto.AnswerGenerationResponseDTO;
import com.enterprise.rag.dto.ConversationMessageDTO;
import com.enterprise.rag.entity.User;
import com.enterprise.rag.repository.UserRepository;

import lombok.RequiredArgsConstructor;

import org.springframework.security.core.Authentication;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.stereotype.Service;

import java.util.List;

@Service
@RequiredArgsConstructor
public class AnswerGenerationService {

    private final AnswerGenerationClient answerGenerationClient;
    private final UserRepository userRepository;

    public AnswerGenerationResponseDTO generateAnswer(
            String query,
            Integer topK,
            Integer candidateLimit,
            String chunkType,
            List<ConversationMessageDTO> conversationHistory) {

        Authentication authentication =
                SecurityContextHolder.getContext().getAuthentication();

        if (authentication == null
                || !authentication.isAuthenticated()
                || authentication.getPrincipal().equals("anonymousUser")) {
            throw new RuntimeException("Authentication required");
        }

        String email = authentication.getName();

        User user = userRepository.findByEmail(email)
                .orElseThrow(() -> new RuntimeException("User not found"));

        if (!Boolean.TRUE.equals(user.getActive())) {
            throw new RuntimeException("User account is inactive");
        }

        List<String> roles = authentication.getAuthorities()
                .stream()
                .map(authority -> authority.getAuthority()
                        .replace("ROLE_", ""))
                .toList();

        if (roles.isEmpty()) {
            throw new RuntimeException("User has no assigned roles");
        }

        AnswerGenerationRequestDTO request =
                new AnswerGenerationRequestDTO(
                        user.getTenantId(),
                        user.getId(),
                        roles,
                        query,
                        topK != null ? topK : 5,
                        candidateLimit != null ? candidateLimit : 20,
                        chunkType,
                        conversationHistory != null
                                ? conversationHistory
                                : List.of()
                );

        return answerGenerationClient.generateAnswer(request);
    }
}