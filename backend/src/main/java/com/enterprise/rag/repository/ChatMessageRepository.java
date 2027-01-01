
package com.enterprise.rag.repository;

import com.enterprise.rag.entity.ChatMessage;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.UUID;

public interface ChatMessageRepository extends JpaRepository<ChatMessage, UUID> {

    // Retrieve all messages in a chat session, oldest first.
    List<ChatMessage> findAllBySessionIdOrderByCreatedAtAsc(UUID sessionId);

    // Retrieve the 10 most recent messages, newest first.
    List<ChatMessage> findTop10BySessionIdOrderByCreatedAtDesc(UUID sessionId);
}
