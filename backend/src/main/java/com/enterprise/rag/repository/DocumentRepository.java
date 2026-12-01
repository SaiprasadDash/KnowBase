
package com.enterprise.rag.repository;

import com.enterprise.rag.entity.Document;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

public interface DocumentRepository extends JpaRepository<Document, UUID> {

    List<Document> findAllByTenantId(UUID tenantId);

    Optional<Document> findByIdAndTenantId(UUID id, UUID tenantId);

}
