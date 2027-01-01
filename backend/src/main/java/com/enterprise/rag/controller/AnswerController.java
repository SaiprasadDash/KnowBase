package com.enterprise.rag.controller;

import com.enterprise.rag.dto.AnswerGenerationApiRequestDTO;
import com.enterprise.rag.dto.AnswerGenerationResponseDTO;
import com.enterprise.rag.service.AnswerGenerationService;

import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api/answers")
public class AnswerController {

    private final AnswerGenerationService answerGenerationService;

    public AnswerController(
            AnswerGenerationService answerGenerationService) {
        this.answerGenerationService = answerGenerationService;
    }

    @PostMapping("/generate")
    public ResponseEntity<AnswerGenerationResponseDTO> generateAnswer(
            @RequestBody AnswerGenerationApiRequestDTO request) {

        AnswerGenerationResponseDTO response =
                answerGenerationService.generateAnswer(
                        request.query(),
                        request.topK(),
                        request.candidateLimit(),
                        request.chunkType(),
                        java.util.List.of()
                );

        return ResponseEntity.ok(response);
    }
}