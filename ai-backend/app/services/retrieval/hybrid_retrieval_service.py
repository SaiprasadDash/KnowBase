
from uuid import UUID

from sqlalchemy.orm import Session

from app.repositories.retrieval_repository import (
    search_similar_chunks,
)

from app.services.bm25.bm25_retrieval_service import (
    search_bm25,
)

from app.services.embedding.embedding_service import (
    generate_query_embedding,
)

from app.services.retrieval.reranker_service import (
    rerank_chunks,
)


# ---------------------------------------------------------
# 1. RECIPROCAL RANK FUSION
# ---------------------------------------------------------

def reciprocal_rank_fusion(
    vector_results,
    keyword_results,
    k: int = 60,
):
    """
    Combine vector and BM25 rankings using Reciprocal Rank Fusion.

    - Rank unique chunk contents.
    - Preserve all distinct authorized document mappings.
    - Store vector and BM25 scores independently.
    - Give each retrieval method one contribution per unique chunk.
    """

    if k <= 0:
        raise ValueError("k must be positive.")

    fused_results = {}

    result_lists = [
        ("vector", vector_results),
        ("bm25", keyword_results),
    ]

    for source, results in result_lists:

        seen_in_list = set()
        unique_rank = 0

        for chunk in results:

            chunk_id = chunk["chunk_content_id"]

            if chunk_id not in fused_results:
                fused_results[chunk_id] = {
                    **dict(chunk),
                    "rrf_score": 0.0,
                    "document_mappings": [],
                    "vector_distance": None,
                    "bm25_score": None,
                    "vector_rank": None,
                    "bm25_rank": None,
                }

            fused_chunk = fused_results[chunk_id]

            # Preserve retrieval-specific information.
            if source == "vector":
                fused_chunk["vector_distance"] = chunk.get("distance")
            else:
                fused_chunk["bm25_score"] = chunk.get("bm25_score")

            # Preserve every distinct authorized document mapping.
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

            # One RRF contribution per unique chunk per retrieval method.
            if chunk_id not in seen_in_list:

                unique_rank += 1

                fused_chunk["rrf_score"] += (
                    1.0 / (k + unique_rank)
                )

                fused_chunk[f"{source}_rank"] = unique_rank

                seen_in_list.add(chunk_id)

    return sorted(
        fused_results.values(),
        key=lambda chunk: chunk["rrf_score"],
        reverse=True,
    )


# ---------------------------------------------------------
# 2. HYBRID RETRIEVAL
# ---------------------------------------------------------

def retrieve_hybrid_chunks(
    db: Session,
    tenant_id: UUID,
    user_id: UUID,
    roles: list[str],
    query: str,
    top_k: int = 5,
    candidate_limit: int = 20,
    chunk_type: str | None = None,
):
    """
    Permission-aware hybrid retrieval.

    Pipeline:

    1. Generate query embedding.
    2. Execute vector retrieval.
    3. Execute modular BM25 retrieval.
    4. Combine rankings using RRF.
    5. Rerank unique chunk content using BGE.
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

    if not user_id or not tenant_id:
        raise ValueError(
            "Authenticated user and tenant are required."
        )

    if not roles:
        raise ValueError(
            "Authenticated user roles are required."
        )

    # -----------------------------------------------------
    # 1. GENERATE QUERY EMBEDDING
    # -----------------------------------------------------

    query_embedding = generate_query_embedding(query)

    # -----------------------------------------------------
    # 2. VECTOR RETRIEVAL
    # -----------------------------------------------------

    vector_results = search_similar_chunks(
        db=db,
        tenant_id=tenant_id,
        user_id=user_id,
        roles=roles,
        query_embedding=query_embedding,
        top_k=candidate_limit,
        chunk_type=chunk_type,
    )

    # -----------------------------------------------------
    # 3. MODULAR BM25 RETRIEVAL
    # -----------------------------------------------------

    keyword_results = search_bm25(
        db=db,
        tenant_id=tenant_id,
        user_id=user_id,
        query=query,
        chunk_type=chunk_type,
        top_k=candidate_limit,
    )

    # -----------------------------------------------------
    # 4. RECIPROCAL RANK FUSION
    # -----------------------------------------------------

    candidate_results = reciprocal_rank_fusion(
        vector_results=vector_results,
        keyword_results=keyword_results,
        k=60,
    )

    if not candidate_results:
        return []

    # -----------------------------------------------------
    # 5. BGE RERANKING
    # -----------------------------------------------------

    reranked_results = rerank_chunks(
        query=query,
        chunks=candidate_results,
        top_k=len(candidate_results),
    )

    # -----------------------------------------------------
    # 6. RETURN TOP K UNIQUE CHUNKS
    # -----------------------------------------------------

    return reranked_results[:top_k]
