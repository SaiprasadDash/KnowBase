
package com.enterprise.rag.dto;

import jakarta.validation.constraints.Size;

public record CreateChatRequestDTO(

        @Size(max = 255, message = "Chat title cannot exceed 255 characters")
        String title

) {
}
