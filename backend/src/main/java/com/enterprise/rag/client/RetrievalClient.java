
package com.enterprise.rag.client;

import com.enterprise.rag.dto.RetrievalRequestDTO;
import com.enterprise.rag.dto.RetrievalResponseDTO;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.MediaType;
import org.springframework.http.client.JdkClientHttpRequestFactory;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;

import java.net.http.HttpClient;

@Component
public class RetrievalClient {

    private final RestClient restClient;
    private final String internalSecret;

    public RetrievalClient(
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

    public RetrievalResponseDTO search(RetrievalRequestDTO request) {

        return restClient.post()
                .uri("/internal/retrieval/search")
                .header("X-Internal-API-Key", internalSecret)
                .contentType(MediaType.APPLICATION_JSON)
                .body(request)
                .retrieve()
                .body(RetrievalResponseDTO.class);
    }
}
