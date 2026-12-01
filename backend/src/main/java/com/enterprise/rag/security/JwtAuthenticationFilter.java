
package com.enterprise.rag.security;

import com.enterprise.rag.entity.User;
import com.enterprise.rag.repository.UserRepository;

import io.jsonwebtoken.JwtException;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import lombok.RequiredArgsConstructor;

import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.security.web.authentication.WebAuthenticationDetailsSource;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

import java.io.IOException;

@Component
@RequiredArgsConstructor
public class JwtAuthenticationFilter extends OncePerRequestFilter {

        private final JwtService jwtService;
        private final UserRepository userRepository;

        @Override
        protected void doFilterInternal(
                        HttpServletRequest request,
                        HttpServletResponse response,
                        FilterChain filterChain)
                        throws ServletException, IOException {

                // 1. Read Authorization header
                String authHeader = request.getHeader("Authorization");

                // 2. Check whether Bearer token exists
                if (authHeader == null || !authHeader.startsWith("Bearer ")) {
                        filterChain.doFilter(request, response);
                        return;
                }

                // 3. Extract token
                String token = authHeader.substring(7);

                try {
                        // 4. Extract email from token
                        String email = jwtService.extractEmail(token);

                        // 5. Authenticate only if no authentication exists
                        if (email != null &&
                                        SecurityContextHolder.getContext().getAuthentication() == null) {

                                // 6. Find user with roles
                                User user = userRepository.findByEmail(email)
                                                .orElse(null);

                                if (user != null &&
                                                Boolean.TRUE.equals(user.getActive()) &&
                                                jwtService.isTokenValid(token, user.getEmail())) {

                                        // 7. Convert roles into Spring Security authorities
                                        var authorities = user.getRoles()
                                                        .stream()
                                                        .map(role -> new SimpleGrantedAuthority(
                                                                        "ROLE_" + role.getName()))
                                                        .toList();

                                        // 8. Create authentication object
                                        UsernamePasswordAuthenticationToken authentication = new UsernamePasswordAuthenticationToken(
                                                        user.getEmail(),
                                                        null,
                                                        authorities);

                                        authentication.setDetails(
                                                        new WebAuthenticationDetailsSource()
                                                                        .buildDetails(request));

                                        // 9. Set authenticated user
                                        SecurityContextHolder.getContext()
                                                        .setAuthentication(authentication);
                                }
                        }

                } catch (JwtException | IllegalArgumentException exception) {
                        SecurityContextHolder.clearContext();
                }

                // 10. Continue request
                filterChain.doFilter(request, response);
        }
}
