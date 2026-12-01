
package com.enterprise.rag.controller;

import com.enterprise.rag.dto.RegisterRequestDTO;
import com.enterprise.rag.dto.CreateEmployeeRequestDTO;
import com.enterprise.rag.dto.UserResponseDTO;
import com.enterprise.rag.service.UserService;
import com.enterprise.rag.security.JwtService;
import com.enterprise.rag.repository.UserRepository;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;

import java.time.OffsetDateTime;
import java.util.List;
import java.util.UUID;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@WebMvcTest(UserController.class)
@AutoConfigureMockMvc(addFilters = false)
class UserControllerTest {

    @Autowired
    private MockMvc mockMvc;

    @MockitoBean
    private UserService userService;

    @MockitoBean
    private JwtService jwtService;

    @MockitoBean
    private UserRepository userRepository;

    private UUID userId;
    private UUID tenantId;
    private UserResponseDTO userResponse;

    @BeforeEach
    void setUp() {

        userId = UUID.randomUUID();
        tenantId = UUID.randomUUID();

        userResponse = new UserResponseDTO(
                userId,
                tenantId,
                "Test User",
                "test@knowbase.com",
                true,
                OffsetDateTime.now(),
                OffsetDateTime.now());
    }

    // Test 1: Register a new user

    @Test
    void registerUserShouldReturn201() throws Exception {

        when(userService.registerUser(any(RegisterRequestDTO.class)))
                .thenReturn(userResponse);

        mockMvc.perform(post("/api/users/register")
                .contentType("application/json")
                .content("""
                        {
                            "fullName": "Test User",
                            "email": "test@knowbase.com",
                            "password": "Password@123",
                            "companyName": "KnowBase"
                        }
                        """))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.email").value("test@knowbase.com"))
                .andExpect(jsonPath("$.fullName").value("Test User"))
                .andExpect(jsonPath("$.active").value(true));

        verify(userService).registerUser(any(RegisterRequestDTO.class));
    }

    // Test 2: Create an employee

    @Test
    void createEmployeeShouldReturn201() throws Exception {

        when(userService.createEmployee(any(CreateEmployeeRequestDTO.class)))
                .thenReturn(userResponse);

        mockMvc.perform(post("/api/users/employees")
                .contentType("application/json")
                .content("""
                        {
                            "fullName": "Test User",
                            "email": "test@knowbase.com",
                            "password": "Password@123"
                        }
                        """))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.email").value("test@knowbase.com"))
                .andExpect(jsonPath("$.fullName").value("Test User"));

        verify(userService).createEmployee(
                any(CreateEmployeeRequestDTO.class));
    }

    // Test 3: Get all users

    @Test
    void getAllUsersShouldReturn200() throws Exception {

        when(userService.getAllUsers())
                .thenReturn(List.of(userResponse));

        mockMvc.perform(get("/api/users"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$[0].email").value("test@knowbase.com"))
                .andExpect(jsonPath("$[0].fullName").value("Test User"));

        verify(userService).getAllUsers();
    }

    // Test 4: Get user by ID

    @Test
    void getUserByIdShouldReturn200() throws Exception {

        when(userService.getUserById(userId))
                .thenReturn(userResponse);

        mockMvc.perform(get("/api/users/{id}", userId))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.id").value(userId.toString()))
                .andExpect(jsonPath("$.email").value("test@knowbase.com"));

        verify(userService).getUserById(userId);
    }

    // Test 5: Get user by email

    @Test
    void getUserByEmailShouldReturn200() throws Exception {

        when(userService.getUserByEmail("test@knowbase.com"))
                .thenReturn(userResponse);

        mockMvc.perform(get("/api/users/email/{email}", "test@knowbase.com"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.email").value("test@knowbase.com"));

        verify(userService).getUserByEmail("test@knowbase.com");
    }

    // Test 6: Registration validation

    @Test
    void registerUserShouldReturn400WhenRequestIsInvalid() throws Exception {

        mockMvc.perform(post("/api/users/register")
                .contentType("application/json")
                .content("{}"))
                .andExpect(status().isBadRequest());

        verify(userService, never())
                .registerUser(any(RegisterRequestDTO.class));
    }
}
