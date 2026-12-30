
package com.enterprise.rag.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

public record SendChatMessageRequestDTO(

        @NotBlank(message = "Message cannot be empty")
        @Size(max = 10000, message = "Message cannot exceed 10000 characters")
        String content,

        Integer topK,

        Integer candidateLimit,

        String chunkType

) {
}
