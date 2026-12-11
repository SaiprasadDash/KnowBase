
package com.enterprise.rag.dto;

import com.fasterxml.jackson.annotation.JsonProperty;

import java.util.UUID;

public record DocumentProcessingRequestDTO(

        @JsonProperty("tenant_id") UUID tenantId,

        @JsonProperty("document_id") UUID documentId,

        @JsonProperty("version_id") UUID versionId,

        @JsonProperty("file_name") String fileName,

        @JsonProperty("file_type") String fileType,

        @JsonProperty("storage_path") String storagePath

) {
}
