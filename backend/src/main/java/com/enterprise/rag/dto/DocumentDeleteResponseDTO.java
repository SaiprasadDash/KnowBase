package com.enterprise.rag.dto;

import java.time.OffsetDateTime;
import java.util.UUID;

public record DocumentDeleteResponseDTO(
        UUID documentId,
        String title,
        String fileName,
        String status,
        OffsetDateTime deletedAt) {
}