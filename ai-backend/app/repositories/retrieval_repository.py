
from uuid import UUID

from sqlalchemy import select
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
        )
        .order_by(distance.asc())
        .limit(top_k)
    )

    return db.execute(statement).mappings().all()
