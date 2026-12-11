
-- =========================================================
-- V4: Reusable Chunk Storage
-- =========================================================

-- 1. Store unique chunk contents per tenant.
CREATE TABLE chunk_contents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    tenant_id UUID NOT NULL
        REFERENCES tenants(id),

    content_hash VARCHAR(64) NOT NULL,

    content TEXT NOT NULL,

    embedding vector(1536),

    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT chunk_contents_tenant_hash_key
        UNIQUE (tenant_id, content_hash)
);

-- 2. Map document versions to reusable chunk contents.
CREATE TABLE document_version_chunks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    document_version_id UUID NOT NULL
        REFERENCES document_versions(id) ON DELETE CASCADE,

    chunk_content_id UUID NOT NULL
        REFERENCES chunk_contents(id),

    chunk_index INTEGER NOT NULL,

    page_number INTEGER,

    metadata JSONB,

    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT document_version_chunks_version_index_key
        UNIQUE (document_version_id, chunk_index)
);

-- 3. Backfill unique chunk contents.
-- Identical text within the same tenant gets one shared record.
INSERT INTO chunk_contents (
    tenant_id,
    content_hash,
    content
)
SELECT
    d.tenant_id,
    encode(sha256(convert_to(dc.content, 'UTF8')), 'hex'),
    MIN(dc.content)
FROM document_chunks dc
JOIN document_versions dv
    ON dv.id = dc.document_version_id
JOIN documents d
    ON d.id = dv.document_id
GROUP BY
    d.tenant_id,
    encode(sha256(convert_to(dc.content, 'UTF8')), 'hex');

-- 4. Backfill version-to-content mappings.
INSERT INTO document_version_chunks (
    document_version_id,
    chunk_content_id,
    chunk_index,
    page_number,
    metadata,
    created_at
)
SELECT
    dc.document_version_id,
    cc.id,
    dc.chunk_index,
    dc.page_number,
    dc.metadata,
    dc.created_at
FROM document_chunks dc
JOIN document_versions dv
    ON dv.id = dc.document_version_id
JOIN documents d
    ON d.id = dv.document_id
JOIN chunk_contents cc
    ON cc.tenant_id = d.tenant_id
   AND cc.content_hash = encode(
       sha256(convert_to(dc.content, 'UTF8')),
       'hex'
   );

-- 5. Add indexes for common lookup operations.
CREATE INDEX idx_chunk_contents_tenant_id
    ON chunk_contents(tenant_id);

CREATE INDEX idx_document_version_chunks_content_id
    ON document_version_chunks(chunk_content_id);

CREATE INDEX idx_document_version_chunks_version_id
    ON document_version_chunks(document_version_id);
