
package com.enterprise.rag.dto;

import java.util.UUID;

public record MessageCitationResponseDTO(
        UUID id,
        Integer citationNumber,
        UUID chunkId,
        String documentTitle,
        String fileName,
        Integer chunkIndex,
        Integer pageNumber,
        String quotedText,
        Double relevanceScore
) {
}
