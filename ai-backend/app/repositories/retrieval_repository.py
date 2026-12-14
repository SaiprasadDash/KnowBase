
from uuid import UUID

from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.models import (
    Document,
    DocumentVersion,
    ChunkContent,
    DocumentVersionChunk,
)


def search_similar_chunks(
    db: Session,
    tenant_id: UUID,
    query_embedding: list[float],
    top_k: int = 5,
    chunk_type: str | None = None,
):
    """
    Retrieve relevant chunks from the latest completed version
    of each document using cosine distance.
    """

    latest_version_number = (
        select(DocumentVersion.version_number)
        .where(
            DocumentVersion.document_id == Document.id,
            DocumentVersion.processing_status == "COMPLETED",
        )
        .order_by(DocumentVersion.version_number.desc())
        .limit(1)
        .correlate(Document)
        .scalar_subquery()
    )

    distance = ChunkContent.embedding.cosine_distance(
        query_embedding
    ).label("distance")

    filters = []

    if chunk_type:
        filters.append(
            DocumentVersionChunk.metadata_["chunk_type"].astext == chunk_type.upper()
        )

    statement = (
        select(
            ChunkContent.id.label("chunk_content_id"),
            ChunkContent.content,
            DocumentVersionChunk.chunk_index,
            DocumentVersionChunk.page_number,
            DocumentVersionChunk.metadata_,
            DocumentVersion.id.label("version_id"),
            DocumentVersion.version_number,
            Document.id.label("document_id"),
            Document.title.label("document_title"),
            Document.file_name,
            distance,
        )
        .join(
            DocumentVersionChunk,
            DocumentVersionChunk.chunk_content_id == ChunkContent.id,
        )
        .join(
            DocumentVersion,
            DocumentVersion.id == DocumentVersionChunk.document_version_id,
        )
        .join(
            Document,
            Document.id == DocumentVersion.document_id,
        )
        .where(
            ChunkContent.tenant_id == tenant_id,
            Document.tenant_id == tenant_id,
            ChunkContent.embedding.is_not(None),
            Document.status != "DELETED",
            DocumentVersion.processing_status == "COMPLETED",
            DocumentVersion.version_number == latest_version_number,
            *filters,
        )
        .order_by(distance.asc())
        .limit(top_k)
    )

    return db.execute(statement).mappings().all()



def search_keyword_chunks(
    db: Session,
    tenant_id: UUID,
    query: str,
    top_k: int = 20,
    chunk_type: str | None = None,
):
    """
    Retrieve relevant chunks using PostgreSQL Full-Text Search.
    Only searches the latest completed document versions.
    """

    latest_version_number = (
        select(DocumentVersion.version_number)
        .where(
            DocumentVersion.document_id == Document.id,
            DocumentVersion.processing_status == "COMPLETED",
        )
        .order_by(DocumentVersion.version_number.desc())
        .limit(1)
        .correlate(Document)
        .scalar_subquery()
    )

    search_query = func.plainto_tsquery("english", query)

    search_vector = func.to_tsvector(
        "english",
        ChunkContent.content,
    )

    keyword_score = func.ts_rank_cd(
        search_vector,
        search_query,
    ).label("keyword_score")

    filters = []

    if chunk_type:
        filters.append(
            DocumentVersionChunk.metadata_["chunk_type"].astext == chunk_type.upper()
        )

    statement = (
        select(
            ChunkContent.id.label("chunk_content_id"),
            ChunkContent.content,
            DocumentVersionChunk.chunk_index,
            DocumentVersionChunk.page_number,
            DocumentVersionChunk.metadata_,
            DocumentVersion.id.label("version_id"),
            DocumentVersion.version_number,
            Document.id.label("document_id"),
            Document.title.label("document_title"),
            Document.file_name,
            keyword_score,
        )
        .join(
            DocumentVersionChunk,
            DocumentVersionChunk.chunk_content_id == ChunkContent.id,
        )
        .join(
            DocumentVersion,
            DocumentVersion.id == DocumentVersionChunk.document_version_id,
        )
        .join(
            Document,
            Document.id == DocumentVersion.document_id,
        )
        .where(
            ChunkContent.tenant_id == tenant_id,
            Document.tenant_id == tenant_id,
            Document.status != "DELETED",
            DocumentVersion.processing_status == "COMPLETED",
            DocumentVersion.version_number == latest_version_number,
            search_vector.op("@@")(search_query),
            *filters,
        )
        .order_by(keyword_score.desc())
        .limit(top_k)
    )

    return db.execute(statement).mappings().all()