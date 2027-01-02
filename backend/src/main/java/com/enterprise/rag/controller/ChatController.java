
package com.enterprise.rag.controller;

import com.enterprise.rag.dto.ChatMessageResponseDTO;
import com.enterprise.rag.dto.ChatSessionResponseDTO;
import com.enterprise.rag.dto.CreateChatRequestDTO;
import com.enterprise.rag.dto.SendChatMessageRequestDTO;
import com.enterprise.rag.service.ChatMessageService;
import com.enterprise.rag.service.ChatSessionService;

import jakarta.validation.Valid;

import lombok.RequiredArgsConstructor;

import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.HashMap;

@RestController
@RequestMapping("/api/chats")
@RequiredArgsConstructor
public class ChatController {

    private final ChatSessionService chatSessionService;
    private final ChatMessageService chatMessageService;

    // Create a new chat session
    @PostMapping
    public ResponseEntity<ChatSessionResponseDTO> createSession(
            @Valid @RequestBody CreateChatRequestDTO request) {

        ChatSessionResponseDTO response =
                chatSessionService.createSession(request);

        return ResponseEntity.status(HttpStatus.CREATED).body(response);
    }

    // Get all chat sessions belonging to the logged-in user
    @GetMapping
    public ResponseEntity<List<ChatSessionResponseDTO>> getUserSessions() {

        return ResponseEntity.ok(
                chatSessionService.getUserSessions()
        );
    }

    // Get a particular chat session
    @GetMapping("/{sessionId}")
    public ResponseEntity<ChatSessionResponseDTO> getSession(
            @PathVariable UUID sessionId) {

        return ResponseEntity.ok(
                chatSessionService.getSession(sessionId)
        );
    }

    // Close a chat session
    @PatchMapping("/{sessionId}/close")
    public ResponseEntity<ChatSessionResponseDTO> closeSession(
            @PathVariable UUID sessionId) {

        return ResponseEntity.ok(
                chatSessionService.closeSession(sessionId)
        );
    }

    // Send a message and receive an AI-generated answer
    @PostMapping("/{sessionId}/messages")
    public ResponseEntity<ChatMessageResponseDTO> sendMessage(
            @PathVariable UUID sessionId,
            @Valid @RequestBody SendChatMessageRequestDTO request) {

        return ResponseEntity.ok(
                chatMessageService.sendMessage(sessionId, request)
        );
    }

    // Retrieve messages from a chat session
    @GetMapping("/{sessionId}/messages")
    public ResponseEntity<List<ChatMessageResponseDTO>> getMessages(
            @PathVariable UUID sessionId) {

        return ResponseEntity.ok(
                chatMessageService.getMessages(sessionId)
        );
    }

    @DeleteMapping("/{sessionId}")
    public ResponseEntity<Map<String, String>> deleteSession(
            @PathVariable UUID sessionId) {

        chatSessionService.deleteSession(sessionId);

        Map<String, String> response = new HashMap<>();
        response.put("message", "Chat session deleted successfully");

        return ResponseEntity.ok(response);
    }
}
