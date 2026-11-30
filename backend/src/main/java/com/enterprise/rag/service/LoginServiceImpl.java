
package com.enterprise.rag.service;

import com.enterprise.rag.dto.LoginRequestDTO;
import com.enterprise.rag.dto.LoginResponseDTO;
import com.enterprise.rag.dto.UserResponseDTO;
import com.enterprise.rag.entity.User;
import com.enterprise.rag.repository.UserRepository;
import com.enterprise.rag.security.JwtService;

import lombok.RequiredArgsConstructor;

import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;

@Service
@RequiredArgsConstructor
public class LoginServiceImpl implements LoginService {

    private final UserRepository userRepository;
    private final PasswordEncoder passwordEncoder;
    private final JwtService jwtService;

    @Override
    public LoginResponseDTO login(LoginRequestDTO request) {

        // 1. Find user by email
        User user = userRepository.findByEmail(request.getEmail())
                .orElseThrow(() -> new IllegalArgumentException("Invalid email or password"));

        // 2. Check whether account is active
        if (!Boolean.TRUE.equals(user.getActive())) {
            throw new IllegalArgumentException("Account is inactive");
        }

        // 3. Verify password
        if (!passwordEncoder.matches(
                request.getPassword(),
                user.getPasswordHash())) {

            throw new IllegalArgumentException("Invalid email or password");
        }

        // 4. Generate JWT token
        String token = jwtService.generateToken(user.getEmail());

        // 5. Convert User entity to response DTO
        UserResponseDTO userResponse = new UserResponseDTO(
                user.getId(),
                user.getTenantId(),
                user.getFullName(),
                user.getEmail(),
                user.getActive(),
                user.getCreatedAt(),
                user.getUpdatedAt());

        // 6. Return login response
        return new LoginResponseDTO(
                token,
                "Bearer",
                jwtService.getExpirationMs() / 1000,
                userResponse);
    }
}
