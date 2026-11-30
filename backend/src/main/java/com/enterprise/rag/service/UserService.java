
package com.enterprise.rag.service;

import com.enterprise.rag.dto.RegisterRequestDTO;
import com.enterprise.rag.dto.UserResponseDTO;
import com.enterprise.rag.entity.User;
import com.enterprise.rag.repository.UserRepository;
import com.enterprise.rag.entity.Role;
import com.enterprise.rag.entity.Tenant;
import com.enterprise.rag.repository.RoleRepository;
import com.enterprise.rag.repository.TenantRepository;

import lombok.RequiredArgsConstructor;

import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;

import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.UUID;

@Service
@RequiredArgsConstructor
public class UserService {

    private final UserRepository userRepository;
    private final TenantRepository tenantRepository;
    private final RoleRepository roleRepository;
    private final PasswordEncoder passwordEncoder;

    // Register a new user

    @Transactional
    public UserResponseDTO registerUser(RegisterRequestDTO request) {

        // 1. Check whether email is already registered
        if (userRepository.existsByEmail(request.getEmail())) {
            throw new IllegalArgumentException("Email is already registered");
        }

        // 2. Create a new tenant (company)
        Tenant tenant = new Tenant();
        tenant.setName(request.getCompanyName());

        Tenant savedTenant = tenantRepository.save(tenant);

        // 3. Retrieve ADMIN role
        Role adminRole = roleRepository.findByName("ADMIN")
                .orElseThrow(() -> new IllegalStateException("ADMIN role not found"));

        // 4. Create the first user
        User user = new User();

        user.setTenantId(savedTenant.getId());
        user.setFullName(request.getFullName());
        user.setEmail(request.getEmail());
        user.setPasswordHash(passwordEncoder.encode(request.getPassword()));
        user.setActive(true);

        // 5. Assign ADMIN role
        user.getRoles().add(adminRole);

        // 6. Save user and user-role relationship
        User savedUser = userRepository.save(user);

        // 7. Return response
        return mapToResponse(savedUser);
    }

    // Get all users
    public List<UserResponseDTO> getAllUsers() {

        return userRepository.findAll()
                .stream()
                .map(this::mapToResponse)
                .toList();
    }

    // Get user by ID
    public UserResponseDTO getUserById(UUID id) {

        User user = userRepository.findById(id)
                .orElseThrow(() -> new RuntimeException("User not found"));

        return mapToResponse(user);
    }

    // Get user by email
    public UserResponseDTO getUserByEmail(String email) {

        User user = userRepository.findByEmail(email)
                .orElseThrow(() -> new RuntimeException("User not found"));

        return mapToResponse(user);
    }

    // Convert User entity to response DTO
    private UserResponseDTO mapToResponse(User user) {

        return new UserResponseDTO(
                user.getId(),
                user.getTenantId(),
                user.getFullName(),
                user.getEmail(),
                user.getActive(),
                user.getCreatedAt(),
                user.getUpdatedAt());
    }
}
