
package com.enterprise.rag.dto;

import com.fasterxml.jackson.annotation.JsonProperty;

import java.util.List;
import java.util.UUID;

public record RetrievalIdentityDTO(

        @JsonProperty("user_id")
        UUID userId,

        @JsonProperty("tenant_id")
        UUID tenantId,

        @JsonProperty("roles")
        List<String> roles

) {
}
