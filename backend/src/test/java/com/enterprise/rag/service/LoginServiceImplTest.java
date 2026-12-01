
package com.enterprise.rag.service;

import com.enterprise.rag.dto.LoginRequestDTO;
import com.enterprise.rag.dto.LoginResponseDTO;
import com.enterprise.rag.entity.User;
import com.enterprise.rag.repository.UserRepository;
import com.enterprise.rag.security.JwtService;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;

import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import org.springframework.security.crypto.password.PasswordEncoder;

import java.time.OffsetDateTime;
import java.util.Optional;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
class LoginServiceImplTest {

        @Mock
        private UserRepository userRepository;

        @Mock
        private PasswordEncoder passwordEncoder;

        @Mock
        private JwtService jwtService;

        @InjectMocks
        private LoginServiceImpl loginService;

        private User user;

        @BeforeEach
        void setUp() {

                user = new User();

                user.setId(UUID.randomUUID());
                user.setTenantId(UUID.randomUUID());
                user.setFullName("Test User");
                user.setEmail("test@knowbase.com");
                user.setPasswordHash("encodedPassword");
                user.setActive(true);

                user.setCreatedAt(OffsetDateTime.now());
                user.setUpdatedAt(OffsetDateTime.now());
        }

        // Test 1: Successful login

        @Test
        void loginShouldReturnTokenWhenCredentialsAreValid() {

                LoginRequestDTO request = new LoginRequestDTO();
                request.setEmail("test@knowbase.com");
                request.setPassword("Password@123");

                when(userRepository.findByEmail("test@knowbase.com"))
                                .thenReturn(Optional.of(user));

                when(passwordEncoder.matches("Password@123", "encodedPassword"))
                                .thenReturn(true);

                when(jwtService.generateToken("test@knowbase.com"))
                                .thenReturn("mock-jwt-token");

                when(jwtService.getExpirationMs())
                                .thenReturn(3600000L);

                LoginResponseDTO response = loginService.login(request);

                assertNotNull(response);
                assertEquals("mock-jwt-token", response.accessToken());
                assertEquals("Bearer", response.tokenType());
                assertEquals("test@knowbase.com", response.user().email());

                verify(userRepository).findByEmail("test@knowbase.com");
                verify(passwordEncoder).matches("Password@123", "encodedPassword");
                verify(jwtService).generateToken("test@knowbase.com");
        }

        // Test 2: Incorrect password

        @Test
        void loginShouldThrowExceptionWhenPasswordIsIncorrect() {

                LoginRequestDTO request = new LoginRequestDTO();
                request.setEmail("test@knowbase.com");
                request.setPassword("WrongPassword");

                when(userRepository.findByEmail("test@knowbase.com"))
                                .thenReturn(Optional.of(user));

                when(passwordEncoder.matches("WrongPassword", "encodedPassword"))
                                .thenReturn(false);

                IllegalArgumentException exception = assertThrows(
                                IllegalArgumentException.class,
                                () -> loginService.login(request));

                assertEquals("Invalid email or password", exception.getMessage());

                verify(jwtService, never()).generateToken(anyString());
        }

        // Test 3: User does not exist

        @Test
        void loginShouldThrowExceptionWhenUserDoesNotExist() {

                LoginRequestDTO request = new LoginRequestDTO();
                request.setEmail("unknown@knowbase.com");
                request.setPassword("Password@123");

                when(userRepository.findByEmail("unknown@knowbase.com"))
                                .thenReturn(Optional.empty());

                IllegalArgumentException exception = assertThrows(
                                IllegalArgumentException.class,
                                () -> loginService.login(request));

                assertEquals("Invalid email or password", exception.getMessage());

                verify(passwordEncoder, never()).matches(anyString(), anyString());
                verify(jwtService, never()).generateToken(anyString());
        }

        // Test 4: Inactive account

        @Test
        void loginShouldThrowExceptionWhenAccountIsInactive() {

                user.setActive(false);

                LoginRequestDTO request = new LoginRequestDTO();
                request.setEmail("test@knowbase.com");
                request.setPassword("Password@123");

                when(userRepository.findByEmail("test@knowbase.com"))
                                .thenReturn(Optional.of(user));

                IllegalArgumentException exception = assertThrows(
                                IllegalArgumentException.class,
                                () -> loginService.login(request));

                assertEquals("Account is inactive", exception.getMessage());

                verify(passwordEncoder, never()).matches(anyString(), anyString());
                verify(jwtService, never()).generateToken(anyString());
        }

        // Test 5: JWT expiration

        @Test
        void loginShouldReturnCorrectTokenExpiration() {

                LoginRequestDTO request = new LoginRequestDTO();
                request.setEmail("test@knowbase.com");
                request.setPassword("Password@123");

                when(userRepository.findByEmail("test@knowbase.com"))
                                .thenReturn(Optional.of(user));

                when(passwordEncoder.matches("Password@123", "encodedPassword"))
                                .thenReturn(true);

                when(jwtService.generateToken("test@knowbase.com"))
                                .thenReturn("mock-jwt-token");

                when(jwtService.getExpirationMs())
                                .thenReturn(3600000L);

                LoginResponseDTO response = loginService.login(request);

                assertEquals(3600L, response.expiresIn());
        }
}
