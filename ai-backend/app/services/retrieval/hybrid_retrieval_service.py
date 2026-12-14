from uuid import UUID

from sqlalchemy.orm import Session

from app.repositories.retrieval_repository import (
    search_similar_chunks,
    search_keyword_chunks,
)
from app.services.embedding.embedding_service import (
    generate_query_embedding,
)

from app.services.retrieval.reranker_service import rerank_chunks

def reciprocal_rank_fusion(
    vector_results,
    keyword_results,
    k: int = 60,
    top_k: int = 5,
):
    """
    Combine vector search and keyword search rankings
    using Reciprocal Rank Fusion (RRF).
    """

    if k <= 0 or top_k <= 0:
        raise ValueError("k and top_k must be positive.")

    fused_results = {}

    result_lists = [
        vector_results,
        keyword_results,
    ]

    for results in result_lists:
        for rank, chunk in enumerate(results, start=1):

            # Identify a chunk by its document-version mapping.
            chunk_key = (
                chunk["document_id"],
                chunk["version_id"],
                chunk["chunk_content_id"],
            )

            if chunk_key not in fused_results:
                fused_results[chunk_key] = {
                    **dict(chunk),
                    "rrf_score": 0.0,
                }

            # Calculate and accumulate the RRF score.
            fused_results[chunk_key]["rrf_score"] += (
                1.0 / (k + rank)
            )

    ranked_results = sorted(
        fused_results.values(),
        key=lambda chunk: chunk["rrf_score"],
        reverse=True,
    )

    return ranked_results



def retrieve_hybrid_chunks(
    db: Session,
    tenant_id: UUID,
    query: str,
    top_k: int = 5,
    candidate_limit: int = 20,
    chunk_type: str | None = None,
):
    """
    Retrieve relevant chunks using hybrid search.

    1. Generate query embedding.
    2. Execute vector search.
    3. Execute keyword search.
    4. Combine rankings using RRF.
    5. Return the highest-ranked chunks.
    """

    if not query or not query.strip():
        raise ValueError("Search query cannot be empty.")

    if top_k <= 0 or candidate_limit <= 0:
        raise ValueError("Retrieval limits must be positive.")

    if candidate_limit < top_k:
        raise ValueError(
            "candidate_limit must be greater than or equal to top_k."
        )

    # Generate query embedding.
    query_embedding = generate_query_embedding(query)

    # Semantic search.
    vector_results = search_similar_chunks(
        db=db,
        tenant_id=tenant_id,
        query_embedding=query_embedding,
        top_k=candidate_limit,
        chunk_type=chunk_type,
    )

    # Keyword search.
    keyword_results = search_keyword_chunks(
        db=db,
        tenant_id=tenant_id,
        query=query,
        top_k=candidate_limit,
        chunk_type=chunk_type
    )

    # Combine vector and keyword rankings using RRF.
    candidate_results = reciprocal_rank_fusion(
        vector_results=vector_results,
        keyword_results=keyword_results,
        k=60,
    )

    # Rerank candidates using the Cross-Encoder.
    reranked_results = rerank_chunks(
        query=query,
        chunks=candidate_results,
        top_k=candidate_limit,
    )

    # Remove duplicate chunk content while preserving
    # the highest-ranked document-version mapping.
    unique_results = []
    seen_chunk_ids = set()

    for chunk in reranked_results:
        chunk_id = chunk["chunk_content_id"]

        if chunk_id in seen_chunk_ids:
            continue

        seen_chunk_ids.add(chunk_id)
        unique_results.append(chunk)

        if len(unique_results) == top_k:
            break

    return unique_results
