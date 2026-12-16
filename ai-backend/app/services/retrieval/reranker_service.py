
from functools import lru_cache

from fastembed.rerank.cross_encoder import TextCrossEncoder


@lru_cache(maxsize=1)
def get_reranker():
    """
    Load the Cross-Encoder model once and reuse it.
    """

    return TextCrossEncoder(
        # model_name="BAAI/bge-reranker-base",
        model_name="Xenova/ms-marco-MiniLM-L-6-v2",
        cuda=False,
        threads=8,
    )


def rerank_chunks(
    query: str,
    chunks: list[dict],
    top_k: int = 5,
) -> list[dict]:
    """
    Rerank retrieved chunks using a Cross-Encoder.

    1. Combine the query with each candidate chunk.
    2. Generate relevance scores.
    3. Sort chunks by relevance.
    4. Return the highest-ranked chunks.
    """

    if not query or not query.strip():
        raise ValueError("Search query cannot be empty.")

    if top_k <= 0:
        raise ValueError("top_k must be positive.")

    if not chunks:
        return []

    reranker = get_reranker()

    documents = [
        chunk["content"]
        for chunk in chunks
    ]

    document_lengths = [
    len(document.split())
    for document in documents
    ]

    print("Reranker candidate count:", len(documents))
    print("Average document words:", sum(document_lengths) / len(document_lengths))
    print("Maximum document words:", max(document_lengths))

    scores = list(
        reranker.rerank(
            query=query,
            documents=documents,
            batch_size=64,
        )
    )

    if len(scores) != len(chunks):
        raise RuntimeError(
            "Reranker returned an unexpected number of scores."
        )

    ranked_chunks = []

    for chunk, score in zip(chunks, scores):
        ranked_chunk = dict(chunk)
        ranked_chunk["reranker_score"] = float(score)

        ranked_chunks.append(ranked_chunk)

    ranked_chunks.sort(
        key=lambda chunk: chunk["reranker_score"],
        reverse=True,
    )

    return ranked_chunks[:top_k]
