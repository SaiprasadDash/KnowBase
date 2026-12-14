
from uuid import UUID

from sqlalchemy.orm import Session

from app.repositories.retrieval_repository import search_similar_chunks
from app.services.embedding.embedding_service import generate_query_embedding


def retrieve_relevant_chunks(
    db: Session,
    tenant_id: UUID,
    query: str,
    top_k: int = 5,
    candidate_limit: int = 20,
):
    """
    Retrieve relevant chunks and promote document diversity.

    1. Generate the query embedding.
    2. Retrieve a larger candidate set.
    3. Limit repeated chunks from the same document.
    4. Return the best matching chunks.
    """

    if not query or not query.strip():
        raise ValueError("Search query cannot be empty.")

    if top_k <= 0 or candidate_limit <= 0:
        raise ValueError("Retrieval limits must be positive.")

    if candidate_limit < top_k:
        raise ValueError("candidate_limit must be greater than or equal to top_k.")

    query_embedding = generate_query_embedding(query)

    candidates = search_similar_chunks(
        db=db,
        tenant_id=tenant_id,
        query_embedding=query_embedding,
        top_k=candidate_limit,
    )

    selected_chunks = []
    document_chunk_counts = {}

    max_chunks_per_document = 3

    for chunk in candidates:
        document_id = chunk["document_id"]

        current_count = document_chunk_counts.get(document_id, 0)

        if current_count >= max_chunks_per_document:
            continue

        selected_chunks.append(chunk)
        document_chunk_counts[document_id] = current_count + 1

        if len(selected_chunks) >= top_k:
            break

    return selected_chunks
