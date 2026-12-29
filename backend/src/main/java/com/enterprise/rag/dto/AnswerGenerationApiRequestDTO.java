
package com.enterprise.rag.dto;

public record AnswerGenerationApiRequestDTO(
        String query,
        Integer topK,
        Integer candidateLimit,
        String chunkType) {
}
