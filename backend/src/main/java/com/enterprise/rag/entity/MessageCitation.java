
package com.enterprise.rag.entity;

import jakarta.persistence.*;
import lombok.Getter;
import lombok.Setter;

import java.time.OffsetDateTime;
import java.util.UUID;

@Entity
@Table(
        name = "message_citations",
        uniqueConstraints = {
                @UniqueConstraint(
                        name = "uk_message_citations_message_chunk",
                        columnNames = {"message_id", "chunk_id"}
                )
        }
)
@Getter
@Setter
public class MessageCitation {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    @Column(name = "message_id", nullable = false)
    private UUID messageId;

    @Column(name = "chunk_id", nullable = false)
    private UUID chunkId;

    @Column(name = "citation_number")
    private Integer citationNumber;

    @Column(name = "quoted_text", columnDefinition = "TEXT")
    private String quotedText;

    @Column(name = "page_number")
    private Integer pageNumber;

    @Column(name = "relevance_score")
    private Double relevanceScore;

    @Column(name = "created_at", insertable = false, updatable = false)
    private OffsetDateTime createdAt;
}
