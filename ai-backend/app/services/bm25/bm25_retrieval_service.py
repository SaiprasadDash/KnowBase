
from uuid import UUID

from sqlalchemy.orm import Session

from app.repositories.bm25_repository import (
    get_bm25_corpus_data,
    get_bm25_candidate_chunks,
    prepare_bm25_candidates,
    get_bm25_document_mappings,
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
    2. Retrieve GIN-indexed full-text candidates.
    3. Prepare term-frequency statistics.
    4. Calculate BM25 scores.
    5. Rank unique chunk content.
    6. Retrieve all authorized document mappings.
    7. Return ranked chunks with their document mappings.
    """

    if not query or not query.strip():
        raise ValueError("Search query cannot be empty.")

    if top_k <= 0:
        raise ValueError("top_k must be positive.")

    # -----------------------------------------------------
    # 1. GET AUTHORIZED CORPUS STATISTICS
    # -----------------------------------------------------

    corpus_data = get_bm25_corpus_data(
        db=db,
        tenant_id=tenant_id,
        user_id=user_id,
        query=query,
        chunk_type=chunk_type,
    )

    query_terms = corpus_data["query_terms"]

    if not query_terms:
        return []

    if corpus_data["total_documents"] == 0:
        return []

    # -----------------------------------------------------
    # 2. RETRIEVE FULL-TEXT CANDIDATES
    # -----------------------------------------------------

    candidate_rows = get_bm25_candidate_chunks(
        db=db,
        tenant_id=tenant_id,
        user_id=user_id,
        query=query,
        chunk_type=chunk_type,
    )

    if not candidate_rows:
        return []

    # -----------------------------------------------------
    # 3. PREPARE CANDIDATES
    # -----------------------------------------------------

    candidates = prepare_bm25_candidates(
        db=db,
        rows=candidate_rows,
    )

    # -----------------------------------------------------
    # 4. CALCULATE BM25 SCORES AND RANK UNIQUE CHUNKS
    # -----------------------------------------------------

    ranked_chunks = rank_bm25_candidates(
        candidates=candidates,
        query_terms=query_terms,
        document_frequencies=corpus_data[
            "document_frequencies"
        ],
        total_documents=corpus_data["total_documents"],
        average_document_length=corpus_data[
            "average_document_length"
        ],
        top_k=top_k,
    )

    if not ranked_chunks:
        return []

    # -----------------------------------------------------
    # 5. GET RANKED CHUNK IDS
    # -----------------------------------------------------

    ranked_chunk_ids = [
        chunk["chunk_content_id"]
        for chunk in ranked_chunks
    ]

    score_by_chunk_id = {
        chunk["chunk_content_id"]: chunk["bm25_score"]
        for chunk in ranked_chunks
    }

    rank_by_chunk_id = {
        chunk_id: rank
        for rank, chunk_id in enumerate(
            ranked_chunk_ids,
            start=1,
        )
    }

    # -----------------------------------------------------
    # 6. RETRIEVE ALL AUTHORIZED DOCUMENT MAPPINGS
    # -----------------------------------------------------

    mapping_rows = get_bm25_document_mappings(
        db=db,
        tenant_id=tenant_id,
        user_id=user_id,
        chunk_content_ids=ranked_chunk_ids,
        chunk_type=chunk_type,
    )

    # -----------------------------------------------------
    # 7. ATTACH BM25 SCORES TO DOCUMENT MAPPINGS
    # -----------------------------------------------------

    results = []

    for mapping in mapping_rows:
        chunk_id = mapping["chunk_content_id"]

        result = dict(mapping)

        result["bm25_score"] = score_by_chunk_id[chunk_id]

        # Keep keyword_score for compatibility with
        # the existing hybrid retrieval pipeline.
        result["keyword_score"] = score_by_chunk_id[chunk_id]

        results.append(result)

    # Preserve BM25 ranking order.
    results.sort(
        key=lambda item: rank_by_chunk_id[
            item["chunk_content_id"]
        ]
    )

    return results
