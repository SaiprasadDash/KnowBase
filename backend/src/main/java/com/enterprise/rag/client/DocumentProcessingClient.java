
package com.enterprise.rag.client;

import com.enterprise.rag.dto.DocumentProcessingRequestDTO;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;

import java.util.Map;

@Component
public class DocumentProcessingClient {

    private final RestClient restClient;

    public DocumentProcessingClient(
            @Value("${app.ai-backend.base-url}") String baseUrl) {

        this.restClient = RestClient.builder()
                .baseUrl(baseUrl)
                .build();
    }

    public void processDocument(DocumentProcessingRequestDTO request) {

        restClient.post()
                .uri("/internal/documents/process")
                .contentType(MediaType.APPLICATION_JSON)
                .body(request)
                .retrieve()
                .toBodilessEntity();
    }
}
