
package com.enterprise.rag.controller;

import com.enterprise.rag.dto.ApiResponseDTO;
import com.enterprise.rag.dto.DocumentDeleteResponseDTO;
import com.enterprise.rag.dto.DocumentResponseDTO;
import com.enterprise.rag.dto.DocumentVersionResponseDTO;
import com.enterprise.rag.service.DocumentService;

import lombok.RequiredArgsConstructor;

import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;
import org.springframework.http.HttpHeaders;
import org.springframework.http.ContentDisposition;
import org.springframework.core.io.ByteArrayResource;
import java.util.List;
import java.util.UUID;

@RestController
@RequestMapping("/api/documents")
@RequiredArgsConstructor
public class DocumentController {

    private final DocumentService documentService;

    // Upload a document

    @PostMapping(consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
    public ResponseEntity<DocumentResponseDTO> uploadDocument(
            @RequestParam("file") MultipartFile file) {

        DocumentResponseDTO response = documentService.uploadDocument(file);

        return ResponseEntity.status(HttpStatus.CREATED).body(response);
    }

    // Get all documents belonging to the current tenant

    @GetMapping
    public ResponseEntity<List<DocumentResponseDTO>> getAllDocuments() {

        return ResponseEntity.ok(documentService.getAllDocuments());
    }

    // Get a document by ID

    @GetMapping("/{id}")
    public ResponseEntity<DocumentResponseDTO> getDocumentById(
            @PathVariable UUID id) {

        return ResponseEntity.ok(documentService.getDocumentById(id));
    }

    @GetMapping("/{id}/download")
    public ResponseEntity<ByteArrayResource> downloadDocument(
            @PathVariable UUID id) {

        DocumentResponseDTO document = documentService.getDocumentById(id);

        byte[] fileData = documentService.downloadDocument(id);

        ByteArrayResource resource = new ByteArrayResource(fileData);

        return ResponseEntity.ok()
                .contentType(MediaType.APPLICATION_OCTET_STREAM)
                .header(HttpHeaders.CONTENT_DISPOSITION,
                        ContentDisposition.attachment()
                                .filename(document.fileName())
                                .build()
                                .toString())
                .contentLength(fileData.length)
                .body(resource);
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<ApiResponseDTO<DocumentDeleteResponseDTO>> deleteDocument(
            @PathVariable UUID id) {

        DocumentDeleteResponseDTO response = documentService.deleteDocument(id);

        return ResponseEntity.ok(
                ApiResponseDTO.success(
                        "Document deleted successfully",
                        response));
    }

    @GetMapping("/{documentId}/versions")
    public ResponseEntity<ApiResponseDTO<List<DocumentVersionResponseDTO>>> getDocumentVersions(
            @PathVariable UUID documentId) {

        List<DocumentVersionResponseDTO> versions = documentService.getDocumentVersions(documentId);

        return ResponseEntity.ok(
                ApiResponseDTO.success(
                        "Document versions retrieved successfully",
                        versions));
    }
}
