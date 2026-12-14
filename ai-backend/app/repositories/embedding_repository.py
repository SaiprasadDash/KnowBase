
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models import ChunkContent


def get_pending_chunks(
    db: Session,
    tenant_id: UUID,
    limit: int = 32,
):
    """
    Fetch unique chunks that do not have embeddings yet.
    Only fetch chunks belonging to the specified tenant.
    """
    statement = (
        select(ChunkContent)
        .where(
            ChunkContent.tenant_id == tenant_id,
            ChunkContent.embedding.is_(None),
        )
        .order_by(ChunkContent.created_at.asc())
        .limit(limit)
    )

    return db.execute(statement).scalars().all()


def save_chunk_embedding(
    db: Session,
    chunk_id: UUID,
    embedding: list[float],
):
    """
    Save an embedding only if the chunk does not
    already have one.
    """
    statement = (
        update(ChunkContent)
        .where(
            ChunkContent.id == chunk_id,
            ChunkContent.embedding.is_(None),
        )
        .values(embedding=embedding)
    )

    result = db.execute(statement)

    return result.rowcount == 1
