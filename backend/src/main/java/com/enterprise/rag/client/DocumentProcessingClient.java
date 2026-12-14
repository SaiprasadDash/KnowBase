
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
    private final String internalSecret;

    // public DocumentProcessingClient(
    // @Value("${app.ai-backend.base-url}") String baseUrl) {

    // this.restClient = RestClient.builder()
    // .baseUrl(baseUrl)
    // .build();
    // }

    public DocumentProcessingClient(
            @Value("${app.ai-backend.base-url}") String baseUrl,
            @Value("${app.ai-backend.internal-secret}") String internalSecret) {

        this.internalSecret = internalSecret;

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
                .header("X-Internal-API-Key", internalSecret)
                .contentType(MediaType.APPLICATION_JSON)
                .body(request)
                .retrieve()
                .toBodilessEntity();
    }
}
