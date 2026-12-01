
package com.enterprise.rag.dto;

import java.time.OffsetDateTime;
import java.util.UUID;

public record DocumentResponseDTO(
        UUID id,
        UUID tenantId,
        String title,
        String fileName,
        String fileType,
        String status,
        UUID uploadedBy,
        OffsetDateTime createdAt,
        OffsetDateTime updatedAt) {
}
