
package com.enterprise.rag.controller;

import com.enterprise.rag.dto.RetrievalSearchRequestDTO;
import com.enterprise.rag.dto.RetrievalResponseDTO;
import com.enterprise.rag.service.RetrievalService;

import jakarta.validation.Valid;

import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api/retrieval")
public class RetrievalController {

    private final RetrievalService retrievalService;

    public RetrievalController(RetrievalService retrievalService) {
        this.retrievalService = retrievalService;
    }

    @PostMapping("/search")
    public ResponseEntity<RetrievalResponseDTO> search(
            @Valid @RequestBody RetrievalSearchRequestDTO request) {

        RetrievalResponseDTO response = retrievalService.search(
                request.query(),
                request.topK(),
                request.candidateLimit(),
                request.chunkType()
        );

        return ResponseEntity.ok(response);
    }
}
