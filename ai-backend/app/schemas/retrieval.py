
from uuid import UUID

from pydantic import BaseModel, Field


class HybridRetrievalRequest(BaseModel):
    tenant_id: UUID
    user_id: UUID
    roles: list[str] = Field(min_length=1)

    query: str = Field(min_length=1, max_length=5000)

    top_k: int = Field(default=5, ge=1, le=20)
    candidate_limit: int = Field(default=20, ge=1, le=100)

    chunk_type: str | None = None


class RetrievedDocumentMapping(BaseModel):
    document_id: UUID
    version_id: UUID
    version_number: int
    document_title: str
    file_name: str
    chunk_index: int
    page_number: int
    metadata_: dict


class RetrievedChunk(BaseModel):
    chunk_content_id: UUID
    content: str

    # Retrieval scores
    distance: float | None = None
    bm25_score: float | None = None
    rrf_score: float
    reranker_score: float

    # Chunk metadata
    chunk_type: str | None = None

    # Document references
    document_mappings: list[RetrievedDocumentMapping] = Field(
        default_factory=list
    )


class HybridRetrievalResponse(BaseModel):
    query: str
    total_results: int
    results: list[RetrievedChunk]
