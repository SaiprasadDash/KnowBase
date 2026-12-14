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
):
    """
    Combine vector and keyword rankings using RRF.

    Group identical chunk content while preserving
    every distinct document-version mapping.
    """

    if k <= 0:
        raise ValueError("k must be positive.")

    fused_results = {}

    result_lists = [
        vector_results,
        keyword_results,
    ]

    for results in result_lists:
        seen_in_list = set()

        for rank, chunk in enumerate(results, start=1):
            chunk_id = chunk["chunk_content_id"]

            if chunk_id not in fused_results:
                fused_results[chunk_id] = {
                    **dict(chunk),
                    "rrf_score": 0.0,
                    "document_mappings": [],
                }

            fused_chunk = fused_results[chunk_id]

            # Preserve every distinct document location.
            mapping = {
                "document_id": chunk["document_id"],
                "version_id": chunk["version_id"],
                "version_number": chunk["version_number"],
                "document_title": chunk["document_title"],
                "file_name": chunk["file_name"],
                "chunk_index": chunk["chunk_index"],
                "page_number": chunk["page_number"],
                "metadata_": chunk["metadata_"],
            }

            if mapping not in fused_chunk["document_mappings"]:
                fused_chunk["document_mappings"].append(mapping)

            # Count each unique chunk only once per result list.
            if chunk_id not in seen_in_list:
                fused_chunk["rrf_score"] += 1.0 / (k + rank)
                seen_in_list.add(chunk_id)

    return sorted(
        fused_results.values(),
        key=lambda chunk: chunk["rrf_score"],
        reverse=True,
    )


def retrieve_hybrid_chunks(
    db: Session,
    tenant_id: UUID,
    query: str,
    top_k: int = 5,
    candidate_limit: int = 20,
    chunk_type: str | None = None,
):
    """
    Retrieve unique relevant chunks using hybrid search.

    1. Generate query embedding.
    2. Execute vector search.
    3. Execute keyword search.
    4. Combine rankings using RRF.
    5. Rerank unique chunk content.
    6. Return top K unique chunks with document mappings.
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

    # Retrieve semantic candidates.
    vector_results = search_similar_chunks(
        db=db,
        tenant_id=tenant_id,
        query_embedding=query_embedding,
        top_k=candidate_limit,
        chunk_type=chunk_type,
    )

    # Retrieve keyword candidates.
    keyword_results = search_keyword_chunks(
        db=db,
        tenant_id=tenant_id,
        query=query,
        top_k=candidate_limit,
        chunk_type=chunk_type,
    )

    # Fuse rankings and group identical chunk content.
    candidate_results = reciprocal_rank_fusion(
        vector_results=vector_results,
        keyword_results=keyword_results,
        k=60,
    )

    print("RRF OUTPUT KEYS:", candidate_results[0].keys())
    print(
        "DOCUMENT MAPPINGS:",
        candidate_results[0].get("document_mappings")
    )

    # Rerank each unique chunk only once.
    reranked_results = rerank_chunks(
        query=query,
        chunks=candidate_results,
        top_k=len(candidate_results),
    )

    # Return the highest-ranked unique chunks.
    return reranked_results[:top_k]
