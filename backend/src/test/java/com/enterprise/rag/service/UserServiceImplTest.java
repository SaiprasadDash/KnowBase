
package com.enterprise.rag.service;

import com.enterprise.rag.dto.RegisterRequestDTO;
import com.enterprise.rag.dto.CreateEmployeeRequestDTO;
import com.enterprise.rag.dto.UserResponseDTO;
import com.enterprise.rag.entity.Role;
import com.enterprise.rag.entity.Tenant;
import com.enterprise.rag.entity.User;
import com.enterprise.rag.exception.ResourceNotFoundException;
import com.enterprise.rag.repository.RoleRepository;
import com.enterprise.rag.repository.TenantRepository;
import com.enterprise.rag.repository.UserRepository;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;

import org.mockito.ArgumentCaptor;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.security.crypto.password.PasswordEncoder;

import java.util.List;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
class UserServiceImplTest {

    @Mock
    private UserRepository userRepository;

    @Mock
    private TenantRepository tenantRepository;

    @Mock
    private RoleRepository roleRepository;

    @Mock
    private PasswordEncoder passwordEncoder;

    @InjectMocks
    private UserServiceImpl userService;

    private UUID tenantId;
    private UUID adminId;

    private User admin;
    private Role adminRole;
    private Role employeeRole;

    @BeforeEach
    void setUp() {

        tenantId = UUID.randomUUID();
        adminId = UUID.randomUUID();

        admin = new User();
        admin.setId(adminId);
        admin.setTenantId(tenantId);
        admin.setFullName("Admin User");
        admin.setEmail("admin@knowbase.com");
        admin.setPasswordHash("encodedPassword");
        admin.setActive(true);

        adminRole = new Role();
        adminRole.setName("ADMIN");

        employeeRole = new Role();
        employeeRole.setName("EMPLOYEE");
    }

    @AfterEach
    void tearDown() {
        SecurityContextHolder.clearContext();
    }

    private void authenticateAdmin() {

        SecurityContextHolder.getContext().setAuthentication(
                new UsernamePasswordAuthenticationToken(
                        "admin@knowbase.com",
                        "password",
                        List.of(new SimpleGrantedAuthority("ROLE_ADMIN"))));
    }

    // Test 1: Successful company registration

    @Test
    void registerUserShouldCreateTenantAndAdmin() {

        RegisterRequestDTO request = new RegisterRequestDTO();
        request.setFullName("Test User");
        request.setEmail("test@knowbase.com");
        request.setPassword("Password@123");
        request.setCompanyName("KnowBase");

        when(userRepository.existsByEmail(request.getEmail()))
                .thenReturn(false);

        when(tenantRepository.existsByName(request.getCompanyName()))
                .thenReturn(false);

        when(tenantRepository.save(any(Tenant.class)))
                .thenAnswer(invocation -> {
                    Tenant tenant = invocation.getArgument(0);
                    tenant.setId(tenantId);
                    return tenant;
                });

        when(roleRepository.findByName("ADMIN"))
                .thenReturn(Optional.of(adminRole));

        when(passwordEncoder.encode("Password@123"))
                .thenReturn("encodedPassword");

        when(userRepository.saveAndFlush(any(User.class)))
                .thenAnswer(invocation -> {
                    User savedUser = invocation.getArgument(0);
                    savedUser.setId(UUID.randomUUID());
                    return savedUser;
                });

        UserResponseDTO response = userService.registerUser(request);

        assertNotNull(response);
        assertEquals("test@knowbase.com", response.email());
        assertEquals("Test User", response.fullName());
        assertEquals(tenantId, response.tenantId());
        assertTrue(response.active());

        ArgumentCaptor<User> userCaptor = ArgumentCaptor.forClass(User.class);

        verify(userRepository).saveAndFlush(userCaptor.capture());

        User savedUser = userCaptor.getValue();

        assertEquals("encodedPassword", savedUser.getPasswordHash());
        assertTrue(savedUser.getRoles().contains(adminRole));

        verify(tenantRepository).save(any(Tenant.class));
        verify(passwordEncoder).encode("Password@123");
    }

    // Test 2: Duplicate email registration

    @Test
    void registerUserShouldThrowExceptionWhenEmailAlreadyExists() {

        RegisterRequestDTO request = new RegisterRequestDTO();
        request.setEmail("existing@knowbase.com");
        request.setCompanyName("New Company");

        when(userRepository.existsByEmail("existing@knowbase.com"))
                .thenReturn(true);

        IllegalArgumentException exception = assertThrows(
                IllegalArgumentException.class,
                () -> userService.registerUser(request));

        assertEquals(
                "Email is already registered",
                exception.getMessage());

        verify(tenantRepository, never()).save(any(Tenant.class));
        verify(userRepository, never()).saveAndFlush(any(User.class));
    }

    // Test 3: Duplicate company registration

    @Test
    void registerUserShouldThrowExceptionWhenCompanyAlreadyExists() {

        RegisterRequestDTO request = new RegisterRequestDTO();
        request.setEmail("new@knowbase.com");
        request.setCompanyName("KnowBase");

        when(userRepository.existsByEmail("new@knowbase.com"))
                .thenReturn(false);

        when(tenantRepository.existsByName("KnowBase"))
                .thenReturn(true);

        IllegalArgumentException exception = assertThrows(
                IllegalArgumentException.class,
                () -> userService.registerUser(request));

        assertEquals(
                "Company is already registered. Contact your company administrator.",
                exception.getMessage());

        verify(tenantRepository, never()).save(any(Tenant.class));
        verify(userRepository, never()).saveAndFlush(any(User.class));
    }

    // Test 4: Successful employee creation

    @Test
    void createEmployeeShouldAssignEmployeeRoleAndAdminTenant() {

        authenticateAdmin();

        CreateEmployeeRequestDTO request = new CreateEmployeeRequestDTO();
        request.setFullName("John Employee");
        request.setEmail("john@knowbase.com");
        request.setPassword("Employee@123");

        when(userRepository.existsByEmail("john@knowbase.com"))
                .thenReturn(false);

        when(userRepository.findByEmail("admin@knowbase.com"))
                .thenReturn(Optional.of(admin));

        when(roleRepository.findByName("EMPLOYEE"))
                .thenReturn(Optional.of(employeeRole));

        when(passwordEncoder.encode("Employee@123"))
                .thenReturn("encodedEmployeePassword");

        when(userRepository.saveAndFlush(any(User.class)))
                .thenAnswer(invocation -> {
                    User savedUser = invocation.getArgument(0);
                    savedUser.setId(UUID.randomUUID());
                    return savedUser;
                });

        UserResponseDTO response = userService.createEmployee(request);

        assertNotNull(response);
        assertEquals("john@knowbase.com", response.email());
        assertEquals("John Employee", response.fullName());
        assertEquals(tenantId, response.tenantId());
        assertTrue(response.active());

        ArgumentCaptor<User> userCaptor = ArgumentCaptor.forClass(User.class);

        verify(userRepository).saveAndFlush(userCaptor.capture());

        User savedEmployee = userCaptor.getValue();

        assertEquals(tenantId, savedEmployee.getTenantId());
        assertEquals(
                "encodedEmployeePassword",
                savedEmployee.getPasswordHash());
        assertTrue(savedEmployee.getRoles().contains(employeeRole));
    }

    // Test 5: Employee creation with duplicate email

    @Test
    void createEmployeeShouldThrowExceptionWhenEmailAlreadyExists() {

        CreateEmployeeRequestDTO request = new CreateEmployeeRequestDTO();
        request.setFullName("John Employee");
        request.setEmail("existing@knowbase.com");
        request.setPassword("Employee@123");

        when(userRepository.existsByEmail("existing@knowbase.com"))
                .thenReturn(true);

        IllegalArgumentException exception = assertThrows(
                IllegalArgumentException.class,
                () -> userService.createEmployee(request));

        assertEquals(
                "Email is already registered",
                exception.getMessage());

        verify(userRepository, never()).saveAndFlush(any(User.class));
        verify(roleRepository, never()).findByName(anyString());
    }

    // Test 6: Get users belonging to current tenant

    @Test
    void getAllUsersShouldReturnOnlyCurrentTenantUsers() {

        authenticateAdmin();

        User employee = new User();
        employee.setId(UUID.randomUUID());
        employee.setTenantId(tenantId);
        employee.setFullName("John Employee");
        employee.setEmail("john@knowbase.com");
        employee.setActive(true);

        when(userRepository.findByEmail("admin@knowbase.com"))
                .thenReturn(Optional.of(admin));

        when(userRepository.findAllByTenantId(tenantId))
                .thenReturn(List.of(admin, employee));

        List<UserResponseDTO> response = userService.getAllUsers();

        assertEquals(2, response.size());

        assertTrue(response.stream()
                .allMatch(user -> user.tenantId().equals(tenantId)));

        verify(userRepository).findAllByTenantId(tenantId);
    }

    // Test 7: Prevent access to another tenant's user

    @Test
    void getUserByIdShouldThrowExceptionForAnotherTenantUser() {

        authenticateAdmin();

        UUID anotherTenantUserId = UUID.randomUUID();

        when(userRepository.findByEmail("admin@knowbase.com"))
                .thenReturn(Optional.of(admin));

        when(userRepository.findByIdAndTenantId(
                anotherTenantUserId, tenantId))
                .thenReturn(Optional.empty());

        assertThrows(
                ResourceNotFoundException.class,
                () -> userService.getUserById(anotherTenantUserId));

        verify(userRepository).findByIdAndTenantId(
                anotherTenantUserId, tenantId);
    }
}
