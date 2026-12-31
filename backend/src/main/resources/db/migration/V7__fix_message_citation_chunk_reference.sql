ALTER TABLE message_citations
DROP CONSTRAINT message_citations_chunk_id_fkey;

ALTER TABLE message_citations
ADD CONSTRAINT message_citations_chunk_id_fkey
FOREIGN KEY (chunk_id)
REFERENCES document_version_chunks(id)
ON DELETE RESTRICT;