
package com.enterprise.rag.service;

import com.enterprise.rag.dto.DocumentDeleteResponseDTO;
import com.enterprise.rag.dto.DocumentResponseDTO;
import org.springframework.web.multipart.MultipartFile;
import com.enterprise.rag.dto.DocumentVersionResponseDTO;

import java.util.List;
import java.util.UUID;

public interface DocumentService {

    DocumentResponseDTO uploadDocument(MultipartFile file);

    List<DocumentResponseDTO> getAllDocuments();

    DocumentResponseDTO getDocumentById(UUID id);

    byte[] downloadDocument(UUID id);

    DocumentDeleteResponseDTO deleteDocument(UUID id);

    List<DocumentVersionResponseDTO> getDocumentVersions(UUID documentId);

    DocumentVersionResponseDTO uploadNewVersion(UUID documentId, MultipartFile file);

    byte[] downloadDocumentVersion(UUID documentId, Integer versionNumber);
}
