
package com.enterprise.rag.repository;

import com.enterprise.rag.entity.ChatSession;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

public interface ChatSessionRepository extends JpaRepository<ChatSession, UUID> {

    // Get all chat sessions belonging to a specific user and tenant.
    List<ChatSession> findAllByTenantIdAndUserIdOrderByUpdatedAtDesc(
            UUID tenantId,
            UUID userId
    );

    // Find a chat session only if it belongs to the authenticated user and tenant.
    Optional<ChatSession> findByIdAndTenantIdAndUserId(
            UUID id,
            UUID tenantId,
            UUID userId
    );
}
