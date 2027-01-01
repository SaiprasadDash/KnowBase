package com.enterprise.rag.dto;

public record ConversationMessageDTO(
        String role,
        String content
) {
}