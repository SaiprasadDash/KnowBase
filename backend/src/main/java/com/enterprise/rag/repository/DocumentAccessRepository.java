
package com.enterprise.rag.repository;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import org.springframework.stereotype.Repository;

import com.enterprise.rag.entity.Document;

import java.util.List;
import java.util.UUID;

@Repository
public interface DocumentAccessRepository
        extends JpaRepository<Document, UUID> {

    @Query(value = """
            SELECT EXISTS (
                SELECT 1
                FROM documents d
                JOIN users u
                    ON u.id = :userId
                    AND u.tenant_id = :tenantId
                    AND u.active = TRUE
                WHERE d.id = :documentId
                  AND d.tenant_id = :tenantId
                  AND d.status <> 'DELETED'
                  AND (
                      (:requiredPermission = 'READ' AND d.uploaded_by = :userId)

                      OR EXISTS (
                          SELECT 1
                          FROM user_roles ur
                          JOIN roles r ON r.id = ur.role_id
                          WHERE ur.user_id = :userId
                            AND r.name = 'ADMIN'
                      )

                      OR EXISTS (
                          SELECT 1
                          FROM user_document_access uda
                          WHERE uda.document_id = d.id
                            AND uda.user_id = :userId
                            AND (
                                (:requiredPermission = 'READ'
                                    AND uda.permission IN ('READ', 'WRITE', 'MANAGE'))
                                OR
                                (:requiredPermission = 'WRITE'
                                    AND uda.permission IN ('WRITE', 'MANAGE'))
                                OR
                                (:requiredPermission = 'MANAGE'
                                    AND uda.permission = 'MANAGE')
                            )
                      )

                      OR EXISTS (
                          SELECT 1
                          FROM role_document_access rda
                          JOIN user_roles ur ON ur.role_id = rda.role_id
                          WHERE rda.document_id = d.id
                            AND ur.user_id = :userId
                            AND (
                                (:requiredPermission = 'READ'
                                    AND rda.permission IN ('READ', 'WRITE', 'MANAGE'))
                                OR
                                (:requiredPermission = 'WRITE'
                                    AND rda.permission IN ('WRITE', 'MANAGE'))
                                OR
                                (:requiredPermission = 'MANAGE'
                                    AND rda.permission = 'MANAGE')
                            )
                      )
                  )
            )
            """, nativeQuery = true)
    boolean hasDocumentPermission(
            @Param("documentId") UUID documentId,
            @Param("tenantId") UUID tenantId,
            @Param("userId") UUID userId,
            @Param("requiredPermission") String requiredPermission);


    @Query(value = """
    SELECT d.*
    FROM documents d
    WHERE d.tenant_id = :tenantId
      AND d.status <> 'DELETED'
      AND EXISTS (
          SELECT 1
          FROM users u
          WHERE u.id = :userId
            AND u.tenant_id = :tenantId
            AND u.active = TRUE
      )
      AND (
          -- ADMIN can read all documents in their tenant
          EXISTS (
              SELECT 1
              FROM user_roles ur
              JOIN roles r ON r.id = ur.role_id
              WHERE ur.user_id = :userId
                AND r.name = 'ADMIN'
          )

          -- Document uploader can read their own document
          OR d.uploaded_by = :userId

          -- Direct user permission
          OR EXISTS (
              SELECT 1
              FROM user_document_access uda
              WHERE uda.document_id = d.id
                AND uda.user_id = :userId
                AND uda.permission IN ('READ', 'WRITE', 'MANAGE')
          )

          -- Role-based permission
          OR EXISTS (
              SELECT 1
              FROM role_document_access rda
              JOIN user_roles ur ON ur.role_id = rda.role_id
              WHERE rda.document_id = d.id
                AND ur.user_id = :userId
                AND rda.permission IN ('READ', 'WRITE', 'MANAGE')
          )
      )
    """, nativeQuery = true)
    List<Document> findAccessibleDocuments(
            @Param("tenantId") UUID tenantId,
            @Param("userId") UUID userId);
}
