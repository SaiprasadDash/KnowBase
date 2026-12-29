
package com.enterprise.rag.service;

import com.enterprise.rag.dto.DocumentDeleteResponseDTO;
import com.enterprise.rag.dto.DocumentProcessingRequestDTO;
import com.enterprise.rag.dto.DocumentResponseDTO;
import com.enterprise.rag.entity.Document;
import com.enterprise.rag.entity.User;
import com.enterprise.rag.exception.ResourceConflictException;
import com.enterprise.rag.exception.ResourceNotFoundException;
import com.enterprise.rag.repository.DocumentRepository;
import com.enterprise.rag.repository.UserRepository;
import com.enterprise.rag.dto.DocumentVersionResponseDTO;
import com.enterprise.rag.entity.DocumentVersion;
import com.enterprise.rag.repository.DocumentVersionRepository;
import com.enterprise.rag.client.DocumentProcessingClient;
import com.enterprise.rag.repository.DocumentAccessRepository;
import org.springframework.security.access.AccessDeniedException;

import lombok.RequiredArgsConstructor;

import org.springframework.transaction.support.TransactionSynchronization;
import org.springframework.transaction.support.TransactionSynchronizationManager;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.web.multipart.MultipartFile;
import org.springframework.transaction.annotation.Transactional;

import org.springframework.security.core.Authentication;
import org.springframework.security.core.context.SecurityContextHolder;

import org.apache.tika.Tika;

import lombok.extern.slf4j.Slf4j;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.util.List;
import java.util.Set;
import java.util.UUID;

@Service
@RequiredArgsConstructor
@Slf4j
public class DocumentServiceImpl implements DocumentService {

    private final DocumentRepository documentRepository;
    private final UserRepository userRepository;
    private final DocumentVersionRepository documentVersionRepository;
    private final DocumentProcessingClient documentProcessingClient;
    private final DocumentAccessRepository documentAccessRepository;

    private static final Tika tika = new Tika();

    @Value("${app.document.storage-path}")
    private String storagePath;

    private static final Set<String> ALLOWED_EXTENSIONS = Set.of("pdf", "docx", "txt");

    @Override
    @Transactional
    public DocumentResponseDTO uploadDocument(MultipartFile file) {

        if (file == null || file.isEmpty()) {
            throw new IllegalArgumentException("File cannot be empty");
        }

        String originalFileName = file.getOriginalFilename();

        if (originalFileName == null || originalFileName.isBlank()) {
            throw new IllegalArgumentException("Invalid file name");
        }

        String fileName = originalFileName
                .replace("\\", "/");

        fileName = fileName.substring(fileName.lastIndexOf("/") + 1);

        String extension = fileName.substring(
                fileName.lastIndexOf(".") + 1).toLowerCase();

        if (!ALLOWED_EXTENSIONS.contains(extension)) {
            throw new IllegalArgumentException(
                    "Only PDF, DOCX and TXT files are allowed");
        }

        String detectedType;

        try {
            detectedType = tika.detect(file.getInputStream());
        } catch (IOException exception) {
            throw new IllegalArgumentException(
                    "Unable to detect file type");
        }

        String expectedType = switch (extension) {
            case "pdf" -> "application/pdf";
            case "docx" -> "application/vnd.openxmlformats-officedocument.wordprocessingml.document";
            case "txt" -> "text/plain";
            default -> throw new IllegalArgumentException("Unsupported file type");
        };

        if (!expectedType.equals(detectedType)) {
            throw new IllegalArgumentException(
                    "File extension does not match the actual file content");
        }

        User currentUser = getCurrentUser();

        UUID tenantId = currentUser.getTenantId();

        String storedFileName = UUID.randomUUID() + "." + extension;

        Path tenantDirectory = Path.of(storagePath)
                .resolve(tenantId.toString());

        Path destination = tenantDirectory.resolve(storedFileName);

        try {

            Files.createDirectories(tenantDirectory);

            Files.copy(
                    file.getInputStream(),
                    destination,
                    StandardCopyOption.REPLACE_EXISTING);

            Document document = new Document();

            document.setTenantId(tenantId);
            document.setTitle(fileName);
            document.setFileName(fileName);
            document.setFileType(extension);
            document.setStoragePath(destination.toString());
            document.setStatus("PENDING");
            document.setUploadedBy(currentUser.getId());

            // Save the main document
            Document savedDocument = documentRepository.save(document);

            // Create the first version
            DocumentVersion version = new DocumentVersion();

            version.setDocumentId(savedDocument.getId());
            version.setVersionNumber(1);
            version.setStoragePath(destination.toString());
            version.setProcessingStatus("PENDING");
            version.setFileName(fileName);
            version.setFileType(extension);

            // Save version history
            DocumentVersion savedVersion = documentVersionRepository.save(version);

            // Schedule processing after transaction commits
            scheduleDocumentProcessing(
                    tenantId,
                    savedDocument.getId(),
                    savedVersion);

            return mapToResponse(savedDocument);

        } catch (IOException exception) {

            throw new RuntimeException(
                    "Unable to store document",
                    exception);
        }
    }

    @Override
    public List<DocumentResponseDTO> getAllDocuments() {

        User currentUser = getCurrentUser();

        return documentAccessRepository
                .findAccessibleDocuments(
                        currentUser.getTenantId(),
                        currentUser.getId())
                .stream()
                .map(this::mapToResponse)
                .toList();
    }

    @Override
    public DocumentResponseDTO getDocumentById(UUID id) {

        UUID tenantId = getCurrentUser().getTenantId();
        requireDocumentPermission(id, "READ");

        Document document = documentRepository
                .findByIdAndTenantIdAndStatusNot(id, tenantId, "DELETED")
                .orElseThrow(() -> new ResourceNotFoundException("Document not found"));

        return mapToResponse(document);
    }

    @Override
    public byte[] downloadDocument(UUID id) {

        UUID tenantId = getCurrentUser().getTenantId();
        requireDocumentPermission(id, "READ");

        Document document = documentRepository
                .findByIdAndTenantIdAndStatusNot(id, tenantId, "DELETED")
                .orElseThrow(() -> new ResourceNotFoundException("Document not found"));

        try {
            Path filePath = Path.of(document.getStoragePath());

            if (!Files.exists(filePath)) {
                throw new ResourceNotFoundException(
                        "Document file not found in storage");
            }

            return Files.readAllBytes(filePath);

        } catch (IOException exception) {
            throw new RuntimeException(
                    "Unable to download document", exception);
        }
    }

    @Override
    public DocumentDeleteResponseDTO deleteDocument(UUID id) {

        requireDocumentPermission(id, "MANAGE");

        // Get authenticated user's tenant
        UUID tenantId = getCurrentUser().getTenantId();

        // Find document within the tenant
        Document document = documentRepository
                .findByIdAndTenantId(id, tenantId)
                .orElseThrow(() -> new ResourceNotFoundException("Document not found"));

        // Check whether already deleted
        if ("DELETED".equals(document.getStatus())) {
            throw new ResourceConflictException(
                    "Document has already been deleted");
        }

        // Update document status
        document.setStatus("DELETED");

        // Save updated document
        Document deletedDocument = documentRepository.save(document);

        // Return deletion details
        return new DocumentDeleteResponseDTO(
                deletedDocument.getId(),
                deletedDocument.getTitle(),
                deletedDocument.getFileName(),
                deletedDocument.getStatus(),
                deletedDocument.getUpdatedAt());
    }

    @Override
    public List<DocumentVersionResponseDTO> getDocumentVersions(UUID documentId) {

        UUID tenantId = getCurrentUser().getTenantId();
        requireDocumentPermission(documentId, "READ");

        // Verify that the document belongs to the current tenant
        documentRepository
                .findByIdAndTenantIdAndStatusNot(
                        documentId, tenantId, "DELETED")
                .orElseThrow(() -> new ResourceNotFoundException("Document not found"));

        // Retrieve all versions, newest first
        return documentVersionRepository
                .findAllByDocumentIdOrderByVersionNumberDesc(documentId)
                .stream()
                .map(version -> new DocumentVersionResponseDTO(
                        version.getId(),
                        version.getDocumentId(),
                        version.getVersionNumber(),
                        version.getContentHash(),
                        version.getPageCount(),
                        version.getProcessingStatus(),
                        version.getErrorMessage(),
                        version.getFileName(),
                        version.getFileType(),
                        version.getCreatedAt()))
                .toList();
    }

    @Override
    @Transactional
    public DocumentVersionResponseDTO uploadNewVersion(
            UUID documentId, MultipartFile file) {

        requireDocumentPermission(documentId, "WRITE");

        // 1. Validate the uploaded file
        if (file == null || file.isEmpty()) {
            throw new IllegalArgumentException("File cannot be empty");
        }

        String originalFileName = file.getOriginalFilename();

        if (originalFileName == null || originalFileName.isBlank()) {
            throw new IllegalArgumentException("Invalid file name");
        }

        String fileName = originalFileName.replace("\\", "/");
        fileName = fileName.substring(fileName.lastIndexOf("/") + 1);

        int dotIndex = fileName.lastIndexOf(".");

        if (dotIndex <= 0 || dotIndex == fileName.length() - 1) {
            throw new IllegalArgumentException("Invalid file extension");
        }

        String extension = fileName.substring(dotIndex + 1).toLowerCase();

        if (!ALLOWED_EXTENSIONS.contains(extension)) {
            throw new IllegalArgumentException(
                    "Only PDF, DOCX and TXT files are allowed");
        }

        // 2. Verify actual file type
        String detectedType;

        try {
            detectedType = tika.detect(file.getInputStream());
        } catch (IOException exception) {
            throw new IllegalArgumentException("Unable to detect file type");
        }

        String expectedType = switch (extension) {
            case "pdf" -> "application/pdf";
            case "docx" ->
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document";
            case "txt" -> "text/plain";
            default -> throw new IllegalArgumentException("Unsupported file type");
        };

        if (!expectedType.equals(detectedType)) {
            throw new IllegalArgumentException(
                    "File extension does not match the actual file content");
        }

        // 3. Verify document belongs to the current tenant
        User currentUser = getCurrentUser();
        UUID tenantId = currentUser.getTenantId();

        Document document = documentRepository
                .findByIdAndTenantIdAndStatusNot(
                        documentId, tenantId, "DELETED")
                .orElseThrow(() -> new ResourceNotFoundException("Document not found"));

        // 4. Calculate the next version number
        int nextVersion = documentVersionRepository
                .findTopByDocumentIdOrderByVersionNumberDesc(documentId)
                .map(version -> version.getVersionNumber() + 1)
                .orElse(1);

        // 5. Store the new file separately
        String storedFileName = UUID.randomUUID() + "." + extension;

        Path tenantDirectory = Path.of(storagePath)
                .resolve(tenantId.toString());

        Path destination = tenantDirectory.resolve(storedFileName);

        try {
            Files.createDirectories(tenantDirectory);

            Files.copy(
                    file.getInputStream(),
                    destination,
                    StandardCopyOption.REPLACE_EXISTING);

            // 6. Create version history
            DocumentVersion version = new DocumentVersion();

            version.setDocumentId(document.getId());
            version.setVersionNumber(nextVersion);
            version.setStoragePath(destination.toString());
            version.setProcessingStatus("PENDING");
            version.setFileName(fileName);
            version.setFileType(extension);

            DocumentVersion savedVersion = documentVersionRepository.save(version);

            // 7. Update the main document to point to the latest file
            document.setStoragePath(destination.toString());
            document.setFileName(fileName);
            document.setFileType(extension);
            document.setStatus("PENDING");

            documentRepository.save(document);

            // 8. Schedule processing after transaction commits
            scheduleDocumentProcessing(
                    tenantId,
                    document.getId(),
                    savedVersion);

            // 9. Return version details
            return new DocumentVersionResponseDTO(
                    savedVersion.getId(),
                    savedVersion.getDocumentId(),
                    savedVersion.getVersionNumber(),
                    savedVersion.getContentHash(),
                    savedVersion.getPageCount(),
                    savedVersion.getProcessingStatus(),
                    savedVersion.getErrorMessage(),
                    savedVersion.getFileName(),
                    savedVersion.getFileType(),
                    savedVersion.getCreatedAt());

        } catch (IOException exception) {
            throw new RuntimeException(
                    "Unable to store new document version", exception);
        }
    }

    private User getCurrentUser() {

        Authentication authentication = SecurityContextHolder.getContext().getAuthentication();

        if (authentication == null || !authentication.isAuthenticated()) {
            throw new IllegalStateException("User is not authenticated");
        }

        String email = authentication.getName();

        return userRepository.findByEmail(email)
                .orElseThrow(() -> new ResourceNotFoundException("User not found"));
    }

    private void requireDocumentPermission(
            UUID documentId,
            String requiredPermission) {

        User currentUser = getCurrentUser();

        boolean hasPermission =
                documentAccessRepository.hasDocumentPermission(
                        documentId,
                        currentUser.getTenantId(),
                        currentUser.getId(),
                        requiredPermission
                );

        if (!hasPermission) {
            throw new AccessDeniedException(
                    "You do not have permission to perform this operation");
        }
    }

    @Override
    public byte[] downloadDocumentVersion(UUID documentId, Integer versionNumber) {

        requireDocumentPermission(documentId, "READ");

        // 1. Get authenticated user's tenant
        UUID tenantId = getCurrentUser().getTenantId();

        // 2. Verify document belongs to the tenant and is not deleted
        documentRepository
                .findByIdAndTenantIdAndStatusNot(documentId, tenantId, "DELETED")
                .orElseThrow(() -> new ResourceNotFoundException("Document not found"));

        // 3. Find the requested version
        DocumentVersion version = documentVersionRepository
                .findByDocumentIdAndVersionNumber(documentId, versionNumber)
                .orElseThrow(() -> new ResourceNotFoundException("Document version not found"));

        // 4. Read the requested version's file
        try {
            Path filePath = Path.of(version.getStoragePath());

            if (!Files.exists(filePath)) {
                throw new ResourceNotFoundException(
                        "Document version file not found in storage");
            }

            return Files.readAllBytes(filePath);

        } catch (IOException exception) {
            throw new RuntimeException(
                    "Unable to download document version", exception);
        }
    }

    private void scheduleDocumentProcessing(
            UUID tenantId,
            UUID documentId,
            DocumentVersion version) {

        DocumentProcessingRequestDTO request = new DocumentProcessingRequestDTO(
                tenantId,
                documentId,
                version.getId(),
                version.getFileName(),
                version.getFileType(),
                version.getStoragePath());

        TransactionSynchronizationManager.registerSynchronization(
                new TransactionSynchronization() {

                    @Override
                    public void afterCommit() {

                        try {
                            documentProcessingClient.processDocument(request);

                            log.info(
                                    "Document processing request dispatched. Version ID: {}",
                                    version.getId());

                        } catch (Exception exception) {

                            log.error(
                                    "Failed to dispatch document processing request. Version ID: {}",
                                    version.getId(),
                                    exception);
                        }
                    }
                });
    }

    private DocumentResponseDTO mapToResponse(Document document) {

        return new DocumentResponseDTO(
                document.getId(),
                document.getTenantId(),
                document.getTitle(),
                document.getFileName(),
                document.getFileType(),
                document.getStatus(),
                document.getUploadedBy(),
                document.getCreatedAt(),
                document.getUpdatedAt());
    }
}
