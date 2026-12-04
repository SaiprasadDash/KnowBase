package com.enterprise.rag.dto;

import java.time.OffsetDateTime;
import java.util.UUID;

public record DocumentVersionResponseDTO(
                UUID id,
                UUID documentId,
                Integer versionNumber,
                String contentHash,
                Integer pageCount,
                String processingStatus,
                String errorMessage,
                String fileName,
                String fileType,
                OffsetDateTime createdAt) {
}