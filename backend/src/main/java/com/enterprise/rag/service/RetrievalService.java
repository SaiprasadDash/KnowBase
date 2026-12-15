
package com.enterprise.rag.service;

import com.enterprise.rag.client.RetrievalClient;
import com.enterprise.rag.dto.RetrievalRequestDTO;
import com.enterprise.rag.dto.RetrievalResponseDTO;
import com.enterprise.rag.entity.User;
import com.enterprise.rag.repository.UserRepository;

import org.springframework.security.access.AccessDeniedException;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;

@Service
public class RetrievalService {

    private final RetrievalClient retrievalClient;
    private final UserRepository userRepository;

    public RetrievalService(
            RetrievalClient retrievalClient,
            UserRepository userRepository) {

        this.retrievalClient = retrievalClient;
        this.userRepository = userRepository;
    }

    @Transactional(readOnly = true)
    public RetrievalResponseDTO search(
            String query,
            Integer topK,
            Integer candidateLimit,
            String chunkType) {

        Authentication authentication =
                SecurityContextHolder.getContext().getAuthentication();

        if (authentication == null
                || !authentication.isAuthenticated()
                || authentication.getPrincipal() == null
                || "anonymousUser".equals(authentication.getPrincipal())) {
            throw new AccessDeniedException("Authentication required.");
        }

        String email = authentication.getName();

        User user = userRepository.findByEmail(email)
                .orElseThrow(() ->
                        new AccessDeniedException("Authenticated user not found."));

        if (!Boolean.TRUE.equals(user.getActive())) {
            throw new AccessDeniedException("User account is inactive.");
        }

        List<String> roles = user.getRoles()
                .stream()
                .map(role -> role.getName())
                .toList();

        if (roles.isEmpty()) {
            throw new AccessDeniedException("User has no assigned roles.");
        }

        RetrievalRequestDTO request = new RetrievalRequestDTO(
                user.getTenantId(),
                user.getId(),
                roles,
                query,
                topK != null ? topK : 5,
                candidateLimit != null ? candidateLimit : 20,
                chunkType
        );

        return retrievalClient.search(request);
    }
}
