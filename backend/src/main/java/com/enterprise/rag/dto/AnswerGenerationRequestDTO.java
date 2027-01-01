package com.enterprise.rag.dto;

import com.fasterxml.jackson.annotation.JsonProperty;

import java.util.List;
import java.util.UUID;

public record AnswerGenerationRequestDTO(

        @JsonProperty("tenant_id")
        UUID tenantId,

        @JsonProperty("user_id")
        UUID userId,

        List<String> roles,

        String query,

        @JsonProperty("top_k")
        Integer topK,

        @JsonProperty("candidate_limit")
        Integer candidateLimit,

        @JsonProperty("chunk_type")
        String chunkType,

        @JsonProperty("conversation_history")
        List<ConversationMessageDTO> conversationHistory

) {
}