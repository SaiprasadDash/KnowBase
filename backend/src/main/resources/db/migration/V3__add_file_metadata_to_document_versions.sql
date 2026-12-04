ALTER TABLE document_versions
ADD COLUMN file_name VARCHAR(255),
ADD COLUMN file_type VARCHAR(50);