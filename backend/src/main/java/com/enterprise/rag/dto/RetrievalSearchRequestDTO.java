
package com.enterprise.rag.dto;

import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

public record RetrievalSearchRequestDTO(

        @NotBlank(message = "Search query cannot be empty")
        @Size(max = 5000, message = "Query cannot exceed 5000 characters")
        String query,

        @Min(1)
        @Max(20)
        Integer topK,

        @Min(1)
        @Max(100)
        Integer candidateLimit,

        String chunkType

) {}
