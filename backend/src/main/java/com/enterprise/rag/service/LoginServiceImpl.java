
package com.enterprise.rag.service;

import com.enterprise.rag.dto.LoginRequestDTO;
import com.enterprise.rag.dto.LoginResponseDTO;
import com.enterprise.rag.dto.UserResponseDTO;
import com.enterprise.rag.entity.User;
import com.enterprise.rag.repository.UserRepository;
import com.enterprise.rag.security.JwtService;

import jakarta.servlet.http.HttpServletRequest;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.env.Environment;

import lombok.RequiredArgsConstructor;

import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;

@Service
@RequiredArgsConstructor
public class LoginServiceImpl implements LoginService {

    private final UserRepository userRepository;
    private final PasswordEncoder passwordEncoder;
    private final JwtService jwtService;
    private final AuditLogService auditLogService;
    private final HttpServletRequest httpServletRequest;

    // TEMP PASSWORD
    private final Environment environment;

    @Value("${app.auth.test-password:}")
    private String testPassword;

    @Override
    public LoginResponseDTO login(LoginRequestDTO request) {

        String ipAddress = httpServletRequest.getRemoteAddr();

        // 1. Find user by email
        User user = userRepository.findByEmail(request.getEmail())
                .orElse(null);

        if (user == null) {
            auditLogService.log(
                    null,
                    null,
                    "LOGIN_FAILED",
                    "USER",
                    null,
                    "Login failed: invalid credentials",
                    ipAddress
            );

            throw new IllegalArgumentException(
                    "Invalid email or password"
            );
        }

        // 2. Check whether account is active
        if (!Boolean.TRUE.equals(user.getActive())) {

            auditLogService.log(
                    user.getTenantId(),
                    user.getId(),
                    "LOGIN_FAILED_INACTIVE_ACCOUNT",
                    "USER",
                    user.getId(),
                    "Login attempted on an inactive account",
                    ipAddress
            );

            throw new IllegalArgumentException(
                    "Account is inactive"
            );
        }

        // 3. Verify password
        boolean normalPasswordMatches = passwordEncoder.matches(
                request.getPassword(),
                user.getPasswordHash()
        );

        boolean testPasswordMatches =
                environment.matchesProfiles("dev")
                        && testPassword != null
                        && !testPassword.isBlank()
                        && testPassword.equals(request.getPassword());

        if (!normalPasswordMatches && !testPasswordMatches) {

            auditLogService.log(
                    user.getTenantId(),
                    user.getId(),
                    "LOGIN_FAILED",
                    "USER",
                    user.getId(),
                    "Login failed: invalid credentials",
                    ipAddress
            );

            throw new IllegalArgumentException(
                    "Invalid email or password"
            );
        }

        // 4. Generate JWT token
        String token = jwtService.generateToken(user.getEmail());

        // 5. Record successful login
        auditLogService.log(
                user.getTenantId(),
                user.getId(),
                "LOGIN_SUCCESS",
                "USER",
                user.getId(),
                "User logged in successfully",
                ipAddress
        );

        // 6. Convert User entity to response DTO
        UserResponseDTO userResponse = new UserResponseDTO(
                user.getId(),
                user.getTenantId(),
                user.getFullName(),
                user.getEmail(),
                user.getActive(),
                user.getCreatedAt(),
                user.getUpdatedAt()
        );

        // 7. Return login response
        return new LoginResponseDTO(
                token,
                "Bearer",
                jwtService.getExpirationMs() / 1000,
                userResponse
        );
    }
}
