
package com.enterprise.rag.service;

import com.enterprise.rag.dto.CreateEmployeeRequestDTO;
import com.enterprise.rag.dto.RegisterRequestDTO;
import com.enterprise.rag.dto.UserResponseDTO;

import java.util.List;
import java.util.UUID;

public interface UserService {

    // Register a new user
    UserResponseDTO registerUser(RegisterRequestDTO request);

    // Get all users
    List<UserResponseDTO> getAllUsers();

    // Get user by ID
    UserResponseDTO getUserById(UUID id);

    // Get user by email
    UserResponseDTO getUserByEmail(String email);

    UserResponseDTO createEmployee(CreateEmployeeRequestDTO request);
}
