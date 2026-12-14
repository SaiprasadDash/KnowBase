
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.config import settings
from app.repositories.embedding_repository import (
    get_pending_chunks,
    save_chunk_embedding,
)
from app.services.embedding.embedding_service import (
    generate_embeddings,
)


def generate_pending_embeddings(
    db: Session,
    tenant_id: UUID,
) -> int:
    """
    Generate embeddings for all pending unique chunks
    belonging to a tenant.

    Processes chunks in batches and commits each batch.
    """

    total_embedded = 0

    try:
        while True:
            # Fetch the next batch of pending chunks.
            chunks = get_pending_chunks(
                db=db,
                tenant_id=tenant_id,
                limit=settings.EMBEDDING_BATCH_SIZE,
            )

            if not chunks:
                break

            # Extract text from chunks.
            texts = [chunk.content for chunk in chunks]

            # Generate vectors.
            vectors = generate_embeddings(texts)

            # Save generated vectors.
            for chunk, vector in zip(chunks, vectors):
                if save_chunk_embedding(
                    db=db,
                    chunk_id=chunk.id,
                    embedding=vector,
                ):
                    total_embedded += 1

            # Commit this batch.
            db.commit()

        return total_embedded

    except Exception:
        db.rollback()
        raise
