
package com.enterprise.rag.service;

import com.enterprise.rag.dto.RegisterRequestDTO;
import com.enterprise.rag.dto.UserResponseDTO;
import com.enterprise.rag.entity.Role;
import com.enterprise.rag.entity.Tenant;
import com.enterprise.rag.entity.User;
import com.enterprise.rag.repository.RoleRepository;
import com.enterprise.rag.repository.TenantRepository;
import com.enterprise.rag.repository.UserRepository;
import com.enterprise.rag.exception.ResourceNotFoundException;

import lombok.RequiredArgsConstructor;

import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.security.core.context.SecurityContextHolder;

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

    @Override
    public List<UserResponseDTO> getAllUsers() {

        UUID tenantId = getCurrentTenantId();

        return userRepository.findAllByTenantId(tenantId)
                .stream()
                .map(this::mapToResponse)
                .toList();
    }

    @Override
    public UserResponseDTO getUserById(UUID id) {
        UUID tenantId = getCurrentTenantId();

        User user = userRepository.findByIdAndTenantId(id, tenantId)
                .orElseThrow(() -> new ResourceNotFoundException("User not found"));

        return mapToResponse(user);
    }

    @Override
    public UserResponseDTO getUserByEmail(String email) {
        UUID tenantId = getCurrentTenantId();

        User user = userRepository.findByEmailAndTenantId(email, tenantId)
                .orElseThrow(() -> new ResourceNotFoundException("User not found"));

        return mapToResponse(user);
    }

    private UUID getCurrentTenantId() {

        String email = SecurityContextHolder.getContext()
                .getAuthentication()
                .getName();

        User currentUser = userRepository.findByEmail(email)
                .orElseThrow(() -> new RuntimeException("Authenticated user not found"));

        return currentUser.getTenantId();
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
