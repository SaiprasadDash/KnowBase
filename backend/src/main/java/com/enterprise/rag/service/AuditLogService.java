
package com.enterprise.rag.service;

import com.enterprise.rag.entity.AuditLog;
import com.enterprise.rag.repository.AuditLogRepository;

import lombok.RequiredArgsConstructor;

import org.springframework.stereotype.Service;

import java.util.UUID;

@Service
@RequiredArgsConstructor
public class AuditLogService {

    private final AuditLogRepository auditLogRepository;

    public void log(
            UUID tenantId,
            UUID userId,
            String action,
            String resourceType,
            UUID resourceId,
            String description,
            String ipAddress
    ) {
        AuditLog auditLog = new AuditLog();

        auditLog.setTenantId(tenantId);
        auditLog.setUserId(userId);
        auditLog.setAction(action);
        auditLog.setResourceType(resourceType);
        auditLog.setResourceId(resourceId);
        auditLog.setDescription(description);
        auditLog.setIpAddress(ipAddress);

        auditLogRepository.save(auditLog);
    }
}
