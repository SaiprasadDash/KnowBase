
package com.enterprise.rag.security;

import java.io.IOException;
import java.time.Duration;

import com.enterprise.rag.service.RateLimitService;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import lombok.RequiredArgsConstructor;

import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

import io.github.bucket4j.Bucket;

@Component
@RequiredArgsConstructor
public class RateLimitFilter extends OncePerRequestFilter {

    private final RateLimitService rateLimitService;

    @Override
    protected void doFilterInternal(
            HttpServletRequest request,
            HttpServletResponse response,
            FilterChain filterChain)
            throws ServletException, IOException {

        String path = request.getRequestURI();

        long capacity;
        Duration refillDuration;

        if (path.equals("/api/auth/login")) {
            capacity = 5;
            refillDuration = Duration.ofMinutes(1);

        } else if (path.equals("/api/users/register")) {
            capacity = 5;
            refillDuration = Duration.ofHours(1);

        } else if (path.startsWith("/api/documents")
                && request.getMethod().equals("POST")) {
            capacity = 10;
            refillDuration = Duration.ofMinutes(1);

        } else if (path.startsWith("/api/chat")
                && request.getMethod().equals("POST")) {
            capacity = 20;
            refillDuration = Duration.ofMinutes(1);

        } else {
            filterChain.doFilter(request, response);
            return;
        }

        String clientIp = request.getRemoteAddr();

        String key = path + ":" + clientIp;

        Bucket bucket = rateLimitService.resolveBucket(
                key, capacity, refillDuration);

        if (bucket.tryConsume(1)) {
            filterChain.doFilter(request, response);
        } else {
            response.setStatus(429);
            response.setContentType("application/json");
            response.setCharacterEncoding("UTF-8");

            response.getWriter().write(
                    "{\"message\":\"Too many requests. Please try again later.\"}");
        }
    }
}
