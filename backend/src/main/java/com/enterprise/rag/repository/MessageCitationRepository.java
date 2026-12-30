
package com.enterprise.rag.repository;

import com.enterprise.rag.entity.MessageCitation;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.UUID;

public interface MessageCitationRepository extends JpaRepository<MessageCitation, UUID> {

    // Retrieve all citations associated with a particular assistant message.
    List<MessageCitation> findAllByMessageId(UUID messageId);
    boolean existsByMessageIdAndChunkId(UUID messageId, UUID chunkId);

}
