
package com.enterprise.rag.service;

import com.enterprise.rag.dto.DocumentDeleteResponseDTO;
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

import lombok.RequiredArgsConstructor;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.web.multipart.MultipartFile;
import org.springframework.transaction.annotation.Transactional;

import org.springframework.security.core.Authentication;
import org.springframework.security.core.context.SecurityContextHolder;

import org.apache.tika.Tika;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.util.List;
import java.util.Set;
import java.util.UUID;

@Service
@RequiredArgsConstructor
public class DocumentServiceImpl implements DocumentService {

    private final DocumentRepository documentRepository;
    private final UserRepository userRepository;
    private final DocumentVersionRepository documentVersionRepository;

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

            // Save version history
            documentVersionRepository.save(version);

            return mapToResponse(savedDocument);

        } catch (IOException exception) {

            throw new RuntimeException(
                    "Unable to store document",
                    exception);
        }
    }

    @Override
    public List<DocumentResponseDTO> getAllDocuments() {

        UUID tenantId = getCurrentUser().getTenantId();

        return documentRepository
                .findAllByTenantIdAndStatusNot(tenantId, "DELETED")
                .stream()
                .map(this::mapToResponse)
                .toList();
    }

    @Override
    public DocumentResponseDTO getDocumentById(UUID id) {

        UUID tenantId = getCurrentUser().getTenantId();

        Document document = documentRepository
                .findByIdAndTenantIdAndStatusNot(id, tenantId, "DELETED")
                .orElseThrow(() -> new ResourceNotFoundException("Document not found"));

        return mapToResponse(document);
    }

    @Override
    public byte[] downloadDocument(UUID id) {

        UUID tenantId = getCurrentUser().getTenantId();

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
                        version.getCreatedAt()))
                .toList();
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
