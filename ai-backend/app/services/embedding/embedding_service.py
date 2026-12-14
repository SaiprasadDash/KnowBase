
from functools import lru_cache

import numpy as np
from fastembed import TextEmbedding

from app.core.config import settings


@lru_cache(maxsize=1)
def get_embedding_model() -> TextEmbedding:
    """
    Load the embedding model once and reuse it.
    """
    return TextEmbedding(
        model_name=settings.EMBEDDING_MODEL
    )


def generate_embeddings(texts: list[str]) -> list[list[float]]:
    """
    Generate embeddings for a batch of text chunks.
    """
    if not texts:
        return []

    model = get_embedding_model()

    embeddings = model.embed(
        texts,
        batch_size=settings.EMBEDDING_BATCH_SIZE
    )

    vectors = [
        embedding.tolist()
        for embedding in embeddings
    ]

    # Validate embedding dimensions.
    for vector in vectors:
        if len(vector) != settings.EMBEDDING_DIMENSION:
            raise ValueError(
                f"Expected {settings.EMBEDDING_DIMENSION} dimensions, "
                f"but received {len(vector)}"
            )

    return vectors

def generate_query_embedding(query: str) -> list[float]:
    """
    Generate an embedding for a single user query.
    """
    if not query or not query.strip():
        raise ValueError("Query cannot be empty.")

    model = get_embedding_model()

    embeddings = model.query_embed(query.strip())

    vector = next(embeddings).tolist()

    if len(vector) != settings.EMBEDDING_DIMENSION:
        raise ValueError(
            f"Expected {settings.EMBEDDING_DIMENSION} dimensions, "
            f"but received {len(vector)}"
        )

    return vector
