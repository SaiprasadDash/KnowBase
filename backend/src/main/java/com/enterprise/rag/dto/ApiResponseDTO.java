package com.enterprise.rag.dto;

import java.time.OffsetDateTime;

public record ApiResponseDTO<T>(
        boolean success,
        String message,
        T data,
        OffsetDateTime timestamp) {
    public static <T> ApiResponseDTO<T> success(String message, T data) {
        return new ApiResponseDTO<>(
                true,
                message,
                data,
                OffsetDateTime.now());
    }

    public static <T> ApiResponseDTO<T> error(String message) {
        return new ApiResponseDTO<>(
                false,
                message,
                null,
                OffsetDateTime.now());
    }
}