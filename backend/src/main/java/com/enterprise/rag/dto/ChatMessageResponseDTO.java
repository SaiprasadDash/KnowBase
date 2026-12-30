
package com.enterprise.rag.dto;

import java.time.OffsetDateTime;
import java.util.List;
import java.util.UUID;

public record ChatMessageResponseDTO(
        UUID id,
        String role,
        String content,
        String modelName,
        Integer promptTokens,
        Integer completionTokens,
        Integer latencyMs,
        OffsetDateTime createdAt,
        List<MessageCitationResponseDTO> citations
) {
}
