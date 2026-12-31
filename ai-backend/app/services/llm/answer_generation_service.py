
import re
import logging
import time

from sqlalchemy.orm import Session
from uuid import UUID

from app.services.retrieval.hybrid_retrieval_service import (
    retrieve_hybrid_chunks,
)

from app.services.llm.context_builder import build_context
from app.services.llm.prompt_builder import build_rag_messages
from app.services.llm.groq_service import generate_chat_completion

from app.services.llm.citation_verification_service import (
    verify_answer_citations,
)

logger = logging.getLogger(__name__)

ABSTENTION_MESSAGE = (
    "I couldn't find sufficient information in the available documents."
)


def generate_rag_answer(
    db: Session,
    tenant_id: UUID,
    user_id: UUID,
    roles: list[str],
    query: str,
    top_k: int = 5,
    candidate_limit: int = 20,
    chunk_type: str | None = None,
) -> dict:
    """
    Retrieve authorized document chunks and generate
    a grounded answer using Groq.

    Latency measures the complete RAG answer-generation
    pipeline, including retrieval and citation verification.
    """

    start_time = time.perf_counter()

    model_name = None
    prompt_tokens = None
    completion_tokens = None

    def build_response(
        answer: str,
        abstained: bool,
        citations: list,
    ) -> dict:
        return {
            "query": query,
            "answer": answer,
            "abstained": abstained,
            "total_sources": len(citations),
            "citations": citations,
            "model_name": model_name,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "latency_ms": round(
                (time.perf_counter() - start_time) * 1000
            ),
        }

    # 1. Retrieve relevant authorized chunks
    retrieved_chunks = retrieve_hybrid_chunks(
        db=db,
        tenant_id=tenant_id,
        user_id=user_id,
        roles=roles,
        query=query,
        top_k=top_k,
        candidate_limit=candidate_limit,
        chunk_type=chunk_type,
    )

    logger.info(
        "ANSWER DEBUG | tenant_id=%s | user_id=%s | roles=%s | retrieved_chunks=%d",
        tenant_id,
        user_id,
        roles,
        len(retrieved_chunks),
    )

    # 2. Handle empty retrieval
    if not retrieved_chunks:
        return build_response(
            answer=ABSTENTION_MESSAGE,
            abstained=True,
            citations=[],
        )

    # 3. Build context and preserve source references
    context, sources = build_context(retrieved_chunks)

    logger.info(
        "ANSWER DEBUG | context_length=%d | sources=%d",
        len(context),
        len(sources),
    )

    if not context or not sources:
        return build_response(
            answer=ABSTENTION_MESSAGE,
            abstained=True,
            citations=[],
        )

    # 4. Construct grounded prompt
    messages = build_rag_messages(
        query=query,
        context=context,
    )

    # 5. Generate answer using Groq
    llm_response = generate_chat_completion(
        messages=messages,
        temperature=0.2,
        max_tokens=2048,
    )

    answer = llm_response["content"].strip()

    model_name = llm_response["model_name"]
    prompt_tokens = llm_response["prompt_tokens"]
    completion_tokens = llm_response["completion_tokens"]

    if not answer:
        raise RuntimeError("Groq returned an empty answer.")

    # 6. Validate source references
    citation_pattern = r"\[(S\d+)\]|【(S\d+)】"

    matches = re.findall(citation_pattern, answer)

    cited_source_ids = {
        source_id
        for match in matches
        for source_id in match
        if source_id
    }

    source_lookup = {
        source["source_id"]: source
        for source in sources
    }

    unknown_source_ids = cited_source_ids - set(source_lookup)

    if unknown_source_ids:
        logger.warning(
            "Groq returned unknown source IDs: %s",
            sorted(unknown_source_ids),
        )

        return build_response(
            answer=ABSTENTION_MESSAGE,
            abstained=True,
            citations=[],
        )

    # 7. Detect abstention
    if (
        ABSTENTION_MESSAGE.lower() in answer.lower()
        or not cited_source_ids
    ):
        return build_response(
            answer=ABSTENTION_MESSAGE,
            abstained=True,
            citations=[],
        )

    # 8. Verify factual claims against cited source content
    verification = verify_answer_citations(
        answer=answer,
        sources=[
            source_lookup[source_id]
            for source_id in cited_source_ids
        ],
    )

    if not verification["verified"]:
        logger.warning(
            "Answer citation verification failed: %s",
            verification["reason"],
        )

        return build_response(
            answer=ABSTENTION_MESSAGE,
            abstained=True,
            citations=[],
        )

    # 9. Build citations using backend-owned metadata
    verified_source_ids = {
        source_id
        for claim in verification["verified_claims"]
        for source_id in claim["source_ids"]
    }

    citations = [
        source_lookup[source_id]
        for source_id in sorted(
            verified_source_ids,
            key=lambda value: int(value[1:]),
        )
    ]

    return build_response(
        answer=answer,
        abstained=False,
        citations=citations,
    )
