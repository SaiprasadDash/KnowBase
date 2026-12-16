
from uuid import UUID

from sqlalchemy.orm import Session

from app.repositories.bm25_repository import (
    get_bm25_corpus_data,
    get_bm25_candidate_chunks,
    prepare_bm25_candidates,
)

from app.services.bm25.bm25_service import (
    rank_bm25_candidates,
)


def search_bm25(
    db: Session,
    tenant_id: UUID,
    user_id: UUID,
    query: str,
    chunk_type: str | None = None,
    top_k: int = 20,
):
    """
    Execute permission-aware BM25 retrieval.

    1. Calculate authorized corpus statistics.
    2. Retrieve full-text candidates.
    3. Prepare term-frequency statistics.
    4. Calculate BM25 scores.
    5. Return ranked unique chunks.
    """

    if not query or not query.strip():
        raise ValueError("Search query cannot be empty.")

    if top_k <= 0:
        raise ValueError("top_k must be positive.")

    corpus_data = get_bm25_corpus_data(
        db=db,
        tenant_id=tenant_id,
        user_id=user_id,
        query=query,
        chunk_type=chunk_type,
    )

    query_terms = corpus_data["query_terms"]

    if not query_terms or corpus_data["total_documents"] == 0:
        return []

    candidate_rows = get_bm25_candidate_chunks(
        db=db,
        tenant_id=tenant_id,
        user_id=user_id,
        query=query,
        chunk_type=chunk_type,
    )

    if not candidate_rows:
        return []

    candidates = prepare_bm25_candidates(
        db=db,
        rows=candidate_rows,
    )

    candidate_by_id = {
        row["chunk_content_id"]: row
        for row in candidate_rows
    }

    ranked_chunks = rank_bm25_candidates(
        candidates=candidates,
        query_terms=query_terms,
        document_frequencies=corpus_data["document_frequencies"],
        total_documents=corpus_data["total_documents"],
        average_document_length=corpus_data["average_document_length"],
        top_k=top_k,
    )

    return [
        {
            "chunk_content_id": chunk["chunk_content_id"],
            "content": candidate_by_id[chunk["chunk_content_id"]]["content"],
            "bm25_score": chunk["bm25_score"],
            "keyword_score": chunk["bm25_score"],
        }
        for chunk in ranked_chunks
    ]
