from unittest.mock import patch

from app.services.llm.citation_verification_service import (
    verify_answer_citations,
)

answer = "The project uses PostgreSQL with pgvector【S1】【S2】."

sources = [
    {
        "source_id": "S1",
        "content": "The project uses MongoDB.",
    },
    {
        "source_id": "S2",
        "content": "The project uses PostgreSQL with pgvector.",
    },
]

with (
    patch(
        "app.services.llm.citation_verification_service.extract_claims_with_citations",
        return_value=[
            {
                "claim": "The project uses PostgreSQL with pgvector.",
                "source_ids": ["S1", "S2"],
            }
        ],
    ),
    patch(
        "app.services.llm.citation_verification_service.verify_claim_against_source",
        side_effect=[
            {
                "status": "NOT_SUPPORTED",
                "supported": False,
                "reason": "Source does not support the claim.",
            },
            {
                "status": "SUPPORTED",
                "supported": True,
                "reason": "Source supports the claim.",
            },
        ],
    ),
):
    result = verify_answer_citations(answer, sources)

print("Verified:", result["verified"])
print("Verified claims:", result["verified_claims"])

assert result["verified"] is True
assert result["verified_claims"][0]["source_ids"] == ["S2"]

print("PASS: Only supporting sources were retained.")