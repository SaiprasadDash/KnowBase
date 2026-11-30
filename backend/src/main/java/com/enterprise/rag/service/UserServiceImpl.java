
package com.enterprise.rag.service;

import com.enterprise.rag.dto.RegisterRequestDTO;
import com.enterprise.rag.dto.UserResponseDTO;
import com.enterprise.rag.entity.Role;
import com.enterprise.rag.entity.Tenant;
import com.enterprise.rag.entity.User;
import com.enterprise.rag.repository.RoleRepository;
import com.enterprise.rag.repository.TenantRepository;
import com.enterprise.rag.repository.UserRepository;

import lombok.RequiredArgsConstructor;

import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.UUID;

@Service
@RequiredArgsConstructor
public class UserServiceImpl implements UserService {

    private final UserRepository userRepository;
    private final TenantRepository tenantRepository;
    private final RoleRepository roleRepository;
    private final PasswordEncoder passwordEncoder;

    // Register a new user
    @Override
    @Transactional
    public UserResponseDTO registerUser(RegisterRequestDTO request) {

        if (userRepository.existsByEmail(request.getEmail())) {
            throw new IllegalArgumentException("Email is already registered");
        }

        Tenant tenant = new Tenant();
        tenant.setName(request.getCompanyName());

        Tenant savedTenant = tenantRepository.save(tenant);

        Role adminRole = roleRepository.findByName("ADMIN")
                .orElseThrow(() -> new IllegalStateException("ADMIN role not found"));

        User user = new User();

        user.setTenantId(savedTenant.getId());
        user.setFullName(request.getFullName());
        user.setEmail(request.getEmail());
        user.setPasswordHash(passwordEncoder.encode(request.getPassword()));
        user.setActive(true);

        user.getRoles().add(adminRole);

        User savedUser = userRepository.saveAndFlush(user);

        return mapToResponse(savedUser);
    }

    // Get all users
    @Override
    public List<UserResponseDTO> getAllUsers() {

        return userRepository.findAll()
                .stream()
                .map(this::mapToResponse)
                .toList();
    }

    // Get user by ID
    @Override
    public UserResponseDTO getUserById(UUID id) {

        User user = userRepository.findById(id)
                .orElseThrow(() -> new RuntimeException("User not found"));

        return mapToResponse(user);
    }

    // Get user by email
    @Override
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
