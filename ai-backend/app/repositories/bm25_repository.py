
from uuid import UUID

import re

from sqlalchemy import (
    select,
    func,
    and_,
    distinct,
)
from sqlalchemy.orm import Session

from app.models import (
    Document,
    DocumentVersion,
    ChunkContent,
    DocumentVersionChunk,
)

from app.repositories.retrieval_repository import (
    build_document_access_filter,
)


BM25_K1 = 1.5
BM25_B = 0.75


# ---------------------------------------------------------
# 1. AUTHORIZED BM25 CORPUS
# ---------------------------------------------------------

def get_authorized_bm25_corpus(
    db: Session,
    tenant_id: UUID,
    user_id: UUID,
    chunk_type: str | None = None,
):
    """
    Retrieve unique searchable chunks from documents
    accessible to the current user.

    Each unique chunk is counted only once in the corpus.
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

    access_filter = build_document_access_filter(
        tenant_id=tenant_id,
        user_id=user_id,
    )

    filters = [
        ChunkContent.tenant_id == tenant_id,
        Document.tenant_id == tenant_id,
        Document.status != "DELETED",
        DocumentVersion.processing_status == "COMPLETED",
        DocumentVersion.version_number == latest_version_number,
        ChunkContent.search_vector.is_not(None),
        access_filter,
    ]

    if chunk_type:
        filters.append(
            DocumentVersionChunk.metadata_["chunk_type"].astext
            == chunk_type.upper()
        )

    statement = (
        select(
            ChunkContent.id.label("chunk_content_id"),
            ChunkContent.search_vector,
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
        .where(*filters)
        .distinct(ChunkContent.id)
    )

    return db.execute(statement).mappings().all()


# ---------------------------------------------------------
# 2. EXTRACT TERM FREQUENCIES
# ---------------------------------------------------------

def extract_chunk_term_statistics(
    search_vector: str,
) -> tuple[dict[str, int], int]:
    """
    Extract term frequencies and document length
    from PostgreSQL's textual tsvector representation.
    """

    pattern = re.compile(
        r"'((?:[^']|'')+)':([0-9,]+)"
    )

    term_frequencies = {}
    document_length = 0

    for match in pattern.finditer(search_vector):
        term = match.group(1).replace("''", "'")

        frequency = len(match.group(2).split(","))

        term_frequencies[term] = frequency
        document_length += frequency

    return term_frequencies, document_length


# ---------------------------------------------------------
# 3. CORPUS STATISTICS
# ---------------------------------------------------------

def calculate_corpus_statistics(rows):
    """
    Calculate total unique chunks and average document length.
    """

    total_documents = len(rows)

    if total_documents == 0:
        return {
            "total_documents": 0,
            "average_document_length": 0.0,
        }

    total_length = 0

    for row in rows:
        _, document_length = extract_chunk_term_statistics(
            row["search_vector"]
        )

        total_length += document_length

    return {
        "total_documents": total_documents,
        "average_document_length": (
            total_length / total_documents
        ),
    }


# ---------------------------------------------------------
# 4. DOCUMENT FREQUENCIES
# ---------------------------------------------------------

def calculate_document_frequencies(
    rows,
    query_terms: list[str],
) -> dict[str, int]:
    """
    Calculate the number of unique authorized chunks
    containing each query term.
    """

    document_frequencies = {
        term: 0 for term in set(query_terms)
    }

    for row in rows:
        term_frequencies, _ = extract_chunk_term_statistics(
            row["search_vector"]
        )

        for term in document_frequencies:
            if term in term_frequencies:
                document_frequencies[term] += 1

    return document_frequencies


# ---------------------------------------------------------
# 5. QUERY NORMALIZATION
# ---------------------------------------------------------

def normalize_query_terms(
    db: Session,
    query: str,
) -> list[str]:
    """
    Normalize query terms using PostgreSQL English
    full-text search configuration.
    """

    if not query or not query.strip():
        return []

    statement = select(
        func.unnest(
            func.tsvector_to_array(
                func.to_tsvector("english", query)
            )
        )
    )

    return db.execute(statement).scalars().all()


# ---------------------------------------------------------
# 6. COMPLETE CORPUS DATA
# ---------------------------------------------------------

def get_bm25_corpus_data(
    db: Session,
    tenant_id: UUID,
    user_id: UUID,
    query: str,
    chunk_type: str | None = None,
):
    """
    Prepare all corpus statistics required for BM25 scoring.
    """

    query_terms = normalize_query_terms(db, query)

    if not query_terms:
        return {
            "query_terms": [],
            "total_documents": 0,
            "average_document_length": 0.0,
            "document_frequencies": {},
        }

    rows = get_authorized_bm25_corpus(
        db=db,
        tenant_id=tenant_id,
        user_id=user_id,
        chunk_type=chunk_type,
    )

    corpus_statistics = calculate_corpus_statistics(rows)

    document_frequencies = calculate_document_frequencies(
        rows=rows,
        query_terms=query_terms,
    )

    return {
        "query_terms": query_terms,
        "total_documents": corpus_statistics["total_documents"],
        "average_document_length": corpus_statistics[
            "average_document_length"
        ],
        "document_frequencies": document_frequencies,
    }


# ---------------------------------------------------------
# 7. BM25 CANDIDATE RETRIEVAL
# ---------------------------------------------------------

def get_bm25_candidate_chunks(
    db: Session,
    tenant_id: UUID,
    user_id: UUID,
    query: str,
    chunk_type: str | None = None,
):
    """
    Retrieve unique candidate chunks using PostgreSQL's
    GIN-indexed full-text search.

    No arbitrary UUID-based candidate limit is applied.
    """

    query_ts = func.plainto_tsquery("english", query)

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

    access_filter = build_document_access_filter(
        tenant_id=tenant_id,
        user_id=user_id,
    )

    filters = [
        ChunkContent.tenant_id == tenant_id,
        Document.tenant_id == tenant_id,
        Document.status != "DELETED",
        DocumentVersion.processing_status == "COMPLETED",
        DocumentVersion.version_number == latest_version_number,
        ChunkContent.search_vector.is_not(None),
        ChunkContent.search_vector.op("@@")(query_ts),
        access_filter,
    ]

    if chunk_type:
        filters.append(
            DocumentVersionChunk.metadata_["chunk_type"].astext
            == chunk_type.upper()
        )

    statement = (
        select(
            ChunkContent.id.label("chunk_content_id"),
            ChunkContent.search_vector,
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
        .where(*filters)
        .distinct(ChunkContent.id)
    )

    return db.execute(statement).mappings().all()


# ---------------------------------------------------------
# 8. PREPARE BM25 CANDIDATES
# ---------------------------------------------------------

def prepare_bm25_candidates(rows):
    """
    Convert candidate search vectors into BM25 term statistics.
    """

    candidates = []

    for row in rows:
        term_frequencies, document_length = (
            extract_chunk_term_statistics(
                row["search_vector"]
            )
        )

        candidates.append({
            "chunk_content_id": row["chunk_content_id"],
            "term_frequencies": term_frequencies,
            "document_length": document_length,
        })

    return candidates


# ---------------------------------------------------------
# 9. RETRIEVE AUTHORIZED DOCUMENT MAPPINGS
# ---------------------------------------------------------

def get_bm25_document_mappings(
    db: Session,
    tenant_id: UUID,
    user_id: UUID,
    chunk_content_ids: list[UUID],
    chunk_type: str | None = None,
):
    """
    Retrieve every authorized document-version mapping
    for the supplied unique chunk content IDs.

    This preserves separate document uploads even when
    their chunk content is shared.
    """

    if not chunk_content_ids:
        return []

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

    access_filter = build_document_access_filter(
        tenant_id=tenant_id,
        user_id=user_id,
    )

    filters = [
        ChunkContent.id.in_(chunk_content_ids),
        ChunkContent.tenant_id == tenant_id,
        Document.tenant_id == tenant_id,
        Document.status != "DELETED",
        DocumentVersion.processing_status == "COMPLETED",
        DocumentVersion.version_number == latest_version_number,
        access_filter,
    ]

    if chunk_type:
        filters.append(
            DocumentVersionChunk.metadata_["chunk_type"].astext
            == chunk_type.upper()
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
        .where(*filters)
        .order_by(
            ChunkContent.id,
            Document.id,
            DocumentVersion.version_number,
            DocumentVersionChunk.chunk_index,
        )
    )

    return db.execute(statement).mappings().all()
