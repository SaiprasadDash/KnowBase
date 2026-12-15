
import math


def calculate_bm25_score(
    query_terms: list[str],
    term_frequencies: dict[str, int],
    document_length: int,
    document_frequencies: dict[str, int],
    total_documents: int,
    average_document_length: float,
    k1: float = 1.5,
    b: float = 0.75,
) -> float:
    """
    Calculate the BM25 relevance score for one document.
    """

    if total_documents <= 0 or average_document_length <= 0:
        return 0.0

    if document_length <= 0:
        return 0.0

    score = 0.0

    for term in set(query_terms):
        tf = term_frequencies.get(term, 0)
        df = document_frequencies.get(term, 0)

        if tf <= 0:
            continue

        idf = math.log1p(
            (total_documents - df + 0.5) / (df + 0.5)
        )

        tf_component = (
            tf * (k1 + 1)
        ) / (
            tf + k1 * (
                1 - b + b * document_length / average_document_length
            )
        )

        score += idf * tf_component

    return score


def rank_bm25_candidates(
    candidates: list[dict],
    query_terms: list[str],
    document_frequencies: dict[str, int],
    total_documents: int,
    average_document_length: float,
    top_k: int = 20,
) -> list[dict]:
    """
    Calculate BM25 scores and return candidates
    sorted by relevance.
    """

    ranked_candidates = []

    for candidate in candidates:
        score = calculate_bm25_score(
            query_terms=query_terms,
            term_frequencies=candidate["term_frequencies"],
            document_length=candidate["document_length"],
            document_frequencies=document_frequencies,
            total_documents=total_documents,
            average_document_length=average_document_length,
        )

        ranked_candidates.append({
            **candidate,
            "bm25_score": score,
        })

    ranked_candidates.sort(
        key=lambda item: item["bm25_score"],
        reverse=True,
    )

    return ranked_candidates[:top_k]
