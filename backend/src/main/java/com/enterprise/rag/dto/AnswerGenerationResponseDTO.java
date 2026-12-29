
package com.enterprise.rag.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import java.util.List;
import java.util.UUID;

public record AnswerGenerationResponseDTO(

        String query,
        String answer,
        boolean abstained,

        @JsonProperty("total_sources") Integer totalSources,

        List<AnswerCitationDTO> citations

) {

    public record AnswerCitationDTO(

            @JsonProperty("source_id") String sourceId,

            @JsonProperty("chunk_content_id") UUID chunkContentId,

            List<CitationDocumentDTO> documents

    ) {
    }

    public record CitationDocumentDTO(

            @JsonProperty("document_id") UUID documentId,

            @JsonProperty("version_id") UUID versionId,

            @JsonProperty("version_number") Integer versionNumber,

            @JsonProperty("document_title") String documentTitle,

            @JsonProperty("file_name") String fileName,

            @JsonProperty("chunk_index") Integer chunkIndex,

            @JsonProperty("page_number") Integer pageNumber

    ) {
    }
}
