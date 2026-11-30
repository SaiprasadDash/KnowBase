package com.enterprise.rag.dto;

public record LoginResponseDTO(
        String accessToken,
        String tokenType,
        long expiresIn,
        UserResponseDTO user) {
}
