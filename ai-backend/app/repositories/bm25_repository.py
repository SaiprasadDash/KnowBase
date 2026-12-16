
from uuid import UUID

from sqlalchemy import (
    select,
    func,
    text,
    bindparam,
    cast,
    Text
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
# 2. EXTRACT TERM FREQUENCIES USING POSTGRESQL
# ---------------------------------------------------------

def get_chunk_term_statistics_from_db(
    db: Session,
    chunk_content_ids: list[UUID],
) -> dict[UUID, dict]:
    """
    Extract term frequencies and document lengths
    directly from PostgreSQL tsvector values.

    PostgreSQL extracts lexemes and occurrence positions.
    Python only organizes the returned statistics.
    """

    if not chunk_content_ids:
        return {}

    statement = text("""
        SELECT
            c.id AS chunk_content_id,
            m.matches[1] AS term,
            cardinality(
                string_to_array(m.matches[2], ',')
            ) AS term_frequency

        FROM chunk_contents AS c

        CROSS JOIN LATERAL regexp_matches(
            c.search_vector::text,
            $$'((?:[^']|'')+)':([0-9]+[A-D]?(?:,[0-9]+[A-D]?)*)$$,
            'g'
        ) AS m(matches)

        WHERE c.id IN :chunk_content_ids
          AND c.search_vector IS NOT NULL
    """).bindparams(
        bindparam(
            "chunk_content_ids",
            expanding=True,
        )
    )

    rows = db.execute(
        statement,
        {
            "chunk_content_ids": chunk_content_ids,
        },
    ).mappings().all()

    statistics = {}

    for row in rows:
        chunk_id = row["chunk_content_id"]
        term = row["term"]
        frequency = row["term_frequency"]

        if chunk_id not in statistics:
            statistics[chunk_id] = {
                "term_frequencies": {},
                "document_length": 0,
            }

        statistics[chunk_id]["term_frequencies"][term] = frequency

        statistics[chunk_id]["document_length"] += frequency

    return statistics


# ---------------------------------------------------------
# 3. CORPUS STATISTICS
# ---------------------------------------------------------

def calculate_corpus_statistics(
    rows,
    chunk_statistics: dict[UUID, dict],
):
    """
    Calculate total unique chunks and average document length.
    """

    total_documents = len(rows)

    if total_documents == 0:
        return {
            "total_documents": 0,
            "average_document_length": 0.0,
        }

    total_length = sum(
        chunk_statistics.get(
            row["chunk_content_id"],
            {"document_length": 0},
        )["document_length"]
        for row in rows
    )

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
    chunk_statistics: dict[UUID, dict],
) -> dict[str, int]:
    """
    Calculate the number of unique authorized chunks
    containing each query term.

    Each chunk contributes at most one to a term's DF,
    regardless of its term frequency.
    """

    document_frequencies = {
        term: 0 for term in set(query_terms)
    }

    for row in rows:
        chunk_id = row["chunk_content_id"]

        statistics = chunk_statistics.get(
            chunk_id,
            {"term_frequencies": {}},
        )

        term_frequencies = statistics["term_frequencies"]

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

    if not rows:
        return {
            "query_terms": query_terms,
            "total_documents": 0,
            "average_document_length": 0.0,
            "document_frequencies": {
                term: 0 for term in set(query_terms)
            },
        }

    chunk_content_ids = [
        row["chunk_content_id"]
        for row in rows
    ]

    chunk_statistics = get_chunk_term_statistics_from_db(
        db=db,
        chunk_content_ids=chunk_content_ids,
    )

    corpus_statistics = calculate_corpus_statistics(
        rows=rows,
        chunk_statistics=chunk_statistics,
    )

    document_frequencies = calculate_document_frequencies(
        rows=rows,
        query_terms=query_terms,
        chunk_statistics=chunk_statistics,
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
    Retrieve unique BM25 candidate chunks using PostgreSQL GIN-indexed
    full-text search.

    Strategy:
    1. Strict AND matching.
    2. If fewer than 20 chunks are found, fall back to OR matching.

    No arbitrary candidate limit is applied.
    """

    # Strict AND query.
    and_query = func.plainto_tsquery("english", query)

    # Convert the normalized AND tsquery into an OR tsquery.
    # Example:
    # 'document' & 'manag'
    # becomes:
    # 'document' | 'manag'
    normalized_query = cast(and_query, Text)

    or_query = func.to_tsquery(
        "english",
        func.replace(normalized_query, " & ", " | "),
    )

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

    # Shared filters: preserve tenant isolation, permissions,
    # latest completed version, and document status.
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

    def build_statement(tsquery):
        return (
            select(
                ChunkContent.id.label("chunk_content_id"),
                ChunkContent.content,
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
            .where(
                *filters,
                ChunkContent.search_vector.op("@@")(tsquery),
            )
            .distinct(ChunkContent.id)
        )

    # Stage 1: strict AND matching.
    and_results = (
        db.execute(build_statement(and_query))
        .mappings()
        .all()
    )

    # Stage 2: broaden matching when AND returns too few candidates.
    if len(and_results) < 20:
        or_results = (
            db.execute(build_statement(or_query))
            .mappings()
            .all()
        )

        return or_results

    return and_results



# ---------------------------------------------------------
# 8. PREPARE BM25 CANDIDATES
# ---------------------------------------------------------

def prepare_bm25_candidates(
    db: Session,
    rows,
):
    """
    Convert candidate chunks into BM25 term statistics
    using PostgreSQL extraction.
    """

    if not rows:
        return []

    chunk_content_ids = [
        row["chunk_content_id"]
        for row in rows
    ]

    chunk_statistics = get_chunk_term_statistics_from_db(
        db=db,
        chunk_content_ids=chunk_content_ids,
    )

    candidates = []

    for row in rows:
        chunk_id = row["chunk_content_id"]

        statistics = chunk_statistics.get(
            chunk_id,
            {
                "term_frequencies": {},
                "document_length": 0,
            },
        )

        candidates.append({
            "chunk_content_id": chunk_id,
            "term_frequencies": statistics["term_frequencies"],
            "document_length": statistics["document_length"],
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
