
package com.enterprise.rag.dto;

import com.fasterxml.jackson.annotation.JsonProperty;

import java.util.List;
import java.util.Map;
import java.util.UUID;

public record RetrievalResponseDTO(

        String query,

        @JsonProperty("total_results")
        Integer totalResults,

        List<Map<String, Object>> results

) {}
