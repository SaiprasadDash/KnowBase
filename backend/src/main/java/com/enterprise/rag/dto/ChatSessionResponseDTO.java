
package com.enterprise.rag.dto;

import java.time.OffsetDateTime;
import java.util.UUID;

public record ChatSessionResponseDTO(
        UUID id,
        String title,
        String status,
        OffsetDateTime createdAt,
        OffsetDateTime updatedAt
) {
}
