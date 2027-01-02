package com.enterprise.rag.repository;

import com.enterprise.rag.entity.AuditLog;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.UUID;

@Repository
public interface AuditLogRepository extends JpaRepository<AuditLog, UUID> {

    List<AuditLog> findAllByTenantIdOrderByCreatedAtDesc(UUID tenantId);

    List<AuditLog> findAllByUserIdOrderByCreatedAtDesc(UUID userId);

    List<AuditLog> findAllByTenantIdAndActionOrderByCreatedAtDesc(
            UUID tenantId,
            String action
    );
}
