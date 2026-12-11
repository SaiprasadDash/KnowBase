
package com.enterprise.rag.client;

import com.enterprise.rag.dto.DocumentProcessingRequestDTO;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;
import org.springframework.http.client.JdkClientHttpRequestFactory;

import java.net.http.HttpClient;

import java.util.Map;

@Component
public class DocumentProcessingClient {

    private final RestClient restClient;

    // public DocumentProcessingClient(
    // @Value("${app.ai-backend.base-url}") String baseUrl) {

    // this.restClient = RestClient.builder()
    // .baseUrl(baseUrl)
    // .build();
    // }

    public DocumentProcessingClient(
            @Value("${app.ai-backend.base-url}") String baseUrl) {

        // Force HTTP/1.1: uvicorn doesn't support the HTTP/2 (h2c) upgrade that the
        // JDK HttpClient attempts by default, which causes 422 / "Unsupported
        // upgrade
        // request".
        HttpClient httpClient = HttpClient.newBuilder()
                .version(HttpClient.Version.HTTP_1_1)
                .build();

        this.restClient = RestClient.builder()
                .baseUrl(baseUrl)
                .requestFactory(new JdkClientHttpRequestFactory(httpClient))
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
