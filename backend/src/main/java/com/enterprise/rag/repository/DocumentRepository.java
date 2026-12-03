package com.enterprise.rag.repository;

import com.enterprise.rag.entity.Document;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

public interface DocumentRepository extends JpaRepository<Document, UUID> {

    List<Document> findAllByTenantIdAndStatusNot(
            UUID tenantId, String status);

    Optional<Document> findByIdAndTenantIdAndStatusNot(
            UUID id, UUID tenantId, String status);

    Optional<Document> findByIdAndTenantId(
            UUID id, UUID tenantId);
}