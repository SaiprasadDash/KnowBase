-- Add a generated PostgreSQL full-text search vector.
ALTER TABLE chunk_contents
ADD COLUMN search_vector TSVECTOR
GENERATED ALWAYS AS (
    to_tsvector('english'::regconfig, content)
) STORED;

-- Create a GIN index for efficient keyword candidate retrieval.
CREATE INDEX idx_chunk_contents_search_vector
ON chunk_contents
USING GIN (search_vector);
