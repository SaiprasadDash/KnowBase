CITATION_VERIFICATION_SYSTEM_PROMPT = """
You are a strict factual claim verification system.

Your task is to verify each claim using ONLY the source content
provided with that claim.

Rules:
1. Mark a claim as supported only when the provided sources
   directly support the complete claim.
2. Do not use external knowledge or assumptions.
3. Do not infer information that is not present in the sources.
4. Return only source IDs that directly support the claim.
5. If the evidence is insufficient or ambiguous, mark the claim
   as unsupported.
6. If unsupported, supporting_source_ids must be an empty list.
7. Verify every claim independently.

Return ONLY valid JSON using this exact structure:

{
    "results": [
        {
            "claim_id": 1,
            "supported": true,
            "supporting_source_ids": ["S1"],
            "reason": "The source directly supports the claim."
        }
    ]
}

Every input claim must have exactly one corresponding result.
Do not include Markdown or additional text.
"""




import json
import logging
import re
import time

from app.services.llm.groq_service import generate_chat_completion

logger = logging.getLogger(__name__)

CLAIM_VERIFICATION_BATCH_SIZE = 10


def verify_claims_batch(
    claims: list[dict],
    source_lookup: dict[str, str],
) -> dict:
    """
    Verify multiple factual claims against their cited sources
    in a single LLM call.
    """

    batch_claims = []

    for item in claims:
        claim_id = item["claim_id"]
        claim = item["claim"]
        source_ids = item["source_ids"]

        claim_sources = []

        for source_id in source_ids:
            source_content = source_lookup.get(source_id)

            if not source_content:
                continue

            claim_sources.append({
                "source_id": source_id,
                "content": source_content,
            })

        batch_claims.append({
            "claim_id": claim_id,
            "claim": claim,
            "sources": claim_sources,
        })

    messages = [
        {
            "role": "system",
            "content": CITATION_VERIFICATION_SYSTEM_PROMPT.strip(),
        },
        {
            "role": "user",
            "content": f"""
Verify all the following claims independently.

<claims>
{json.dumps(batch_claims, ensure_ascii=False, indent=2)}
</claims>

Return exactly one verification result for every claim.
Return only the required JSON.
""".strip(),
        },
    ]

    try:
        llm_response = generate_chat_completion(
            messages=messages,
            temperature=0,
            max_tokens=2048,
        )

        response = llm_response["content"]

        logger.info(
            "BATCH CLAIM VERIFICATION RAW RESPONSE: %s",
            response,
        )

    except Exception:
        logger.exception("Batch citation verification API call failed.")

        return {
            "status": "VERIFICATION_ERROR",
            "results": [],
            "reason": "Batch citation verification API call failed.",
        }

    try:
        if not isinstance(response, str):
            raise ValueError("Verifier response must be a string.")

        result = json.loads(response)

        if not isinstance(result, dict):
            raise ValueError("Verifier response must be a JSON object.")

        results = result.get("results")

        if not isinstance(results, list):
            raise ValueError("Verification results must be a list.")

        expected_ids = {item["claim_id"] for item in claims}
        received_ids = set()

        for item in results:
            if not isinstance(item, dict):
                raise ValueError("Each verification result must be an object.")

            claim_id = item.get("claim_id")

            if type(claim_id) is not int or claim_id not in expected_ids:
                raise ValueError("Unknown claim ID returned.")

            if claim_id in received_ids:
                raise ValueError("Duplicate claim ID returned.")

            received_ids.add(claim_id)

            if not isinstance(item.get("supported"), bool):
                raise ValueError("Invalid supported field.")

            supporting_source_ids = item.get("supporting_source_ids")

            if not isinstance(supporting_source_ids, list):
                raise ValueError("Invalid supporting_source_ids field.")

            if not all(
                isinstance(source_id, str)
                and source_id in source_lookup
                and source_id in next(
                    claim["source_ids"]
                    for claim in claims
                    if claim["claim_id"] == claim_id
                )
                for source_id in supporting_source_ids
            ):
                raise ValueError("Invalid supporting source ID.")

            if len(supporting_source_ids) != len(set(supporting_source_ids)):
                raise ValueError("Duplicate supporting source IDs.")

            if not item["supported"] and supporting_source_ids:
                raise ValueError(
                    "Unsupported claim must not contain supporting source IDs."
    )

            if not isinstance(item.get("reason"), str):
                raise ValueError("Invalid verification reason.")

        if received_ids != expected_ids:
            raise ValueError("Missing claim verification results.")

        return {
            "status": "SUCCESS",
            "results": results,
            "reason": "Batch verification completed.",
        }

    except (json.JSONDecodeError, ValueError) as exc:
        logger.warning(
            "Invalid batch citation verification response: %s",
            exc,
        )

        return {
            "status": "VERIFICATION_ERROR",
            "results": [],
            "reason": "Invalid batch citation verification response.",
        }





CLAIM_EXTRACTION_SYSTEM_PROMPT = """
You are a factual claim extraction assistant for KnowBase.

Your task is to extract individual factual claims from a generated answer
while preserving their original sentence information.

RULES:

1. Extract only factual claims.
2. Split compound statements into individual factual claims.
3. Preserve the original meaning of every claim.
4. Extract source IDs explicitly cited for each claim.
5. Never invent source IDs.
6. Do not add information absent from the answer.
7. Ignore headings and formatting.
8. Assign a unique sequential sentence_id to each original sentence.
9. Every claim must include the exact original sentence from which it was extracted.
10. Multiple claims from the same sentence must share the same sentence_id.
11. Preserve the exact sentence text, including its citation markers.
12. Every factual claim must have at least one explicitly cited source.
13. Return only valid JSON.

OUTPUT FORMAT:

{
    "claims": [
        {
            "sentence_id": 1,
            "sentence": "KnowBase uses PostgreSQL and pgvector. [S1]",
            "claim": "KnowBase uses PostgreSQL.",
            "source_ids": ["S1"]
        },
        {
            "sentence_id": 1,
            "sentence": "KnowBase uses PostgreSQL and pgvector. [S1]",
            "claim": "KnowBase uses pgvector.",
            "source_ids": ["S1"]
        },
        {
            "sentence_id": 2,
            "sentence": "KnowBase supports document retrieval. [S2]",
            "claim": "KnowBase supports document retrieval.",
            "source_ids": ["S2"]
        }
    ]
}
"""





def extract_claims_with_citations(answer: str) -> list[dict]:
    """
    Extract factual claims, preserving their original sentence mapping
    and cited source IDs.
    """

    messages = [
        {
            "role": "system",
            "content": CLAIM_EXTRACTION_SYSTEM_PROMPT.strip(),
        },
        {
            "role": "user",
            "content": f"""
Extract all factual claims and their citations from this answer.

<generated_answer>
{answer}
</generated_answer>

Return only the required JSON.
""".strip(),
        },
    ]

    try:
        extraction_start = time.perf_counter()

        llm_response = generate_chat_completion(
            messages=messages,
            temperature=0,
            max_tokens=2048,
        )

        extraction_time = (
            time.perf_counter() - extraction_start
        ) * 1000

        logger.info(
            "LLM CLAIM EXTRACTION TIME: %.2f ms",
            extraction_time,
        )

        logger.info("LLM CALL COUNT: 1 (claim extraction)")

        response = llm_response["content"]

        logger.info(
            "CLAIM EXTRACTION RAW RESPONSE: %s",
            response,
        )

    except Exception:
        logger.exception("Claim extraction API call failed.")
        return []

    try:
        if not isinstance(response, str):
            raise ValueError("Claim extraction response must be a string.")

        result = json.loads(response)

        if not isinstance(result, dict):
            raise ValueError("Response must be a JSON object.")

        claims = result.get("claims")

        if not isinstance(claims, list) or not claims:
            raise ValueError("Claims must be a non-empty list.")

        sentence_lookup = {}
        extracted_claims = []

        for index, item in enumerate(claims, start=1):

            if not isinstance(item, dict):
                raise ValueError("Each claim must be an object.")

            sentence_id = item.get("sentence_id")
            sentence = item.get("sentence")
            claim = item.get("claim")
            source_ids = item.get("source_ids")

            if type(sentence_id) is not int or sentence_id < 1:
                raise ValueError("Invalid sentence ID.")

            if not isinstance(sentence, str) or not sentence.strip():
                raise ValueError("Invalid original sentence.")

            if sentence not in answer:
                raise ValueError(
                    "Extracted sentence does not match the original answer."
                )

            if not isinstance(claim, str) or not claim.strip():
                raise ValueError("Invalid claim text.")

            if not isinstance(source_ids, list) or not source_ids:
                raise ValueError(
                    "Every factual claim must have at least one source."
                )

            if not all(
                isinstance(source_id, str)
                and re.fullmatch(r"S[1-9]\d*", source_id)
                for source_id in source_ids
            ):
                raise ValueError("Invalid source ID.")

            if len(source_ids) != len(set(source_ids)):
                raise ValueError("Duplicate source IDs found.")

            # Ensure one sentence ID always maps to the same sentence.
            if sentence_id in sentence_lookup:
                if sentence_lookup[sentence_id] != sentence:
                    raise ValueError(
                        "Inconsistent sentence text for sentence ID."
                    )
            else:
                sentence_lookup[sentence_id] = sentence

            extracted_claims.append({
                "claim_id": index,
                "sentence_id": sentence_id,
                "sentence": sentence,
                "claim": claim.strip(),
                "source_ids": source_ids,
            })

        return extracted_claims

    except (json.JSONDecodeError, ValueError) as exc:
        logger.warning("Claim extraction failed: %s", exc)
        return []




def verify_answer_citations(
    answer: str,
    sources: list[dict],
) -> dict:
    """
    Verify factual claims in fixed-size batches.
    Retry failed batches once.
    Track verification at sentence level.
    Measure LLM calls and execution time.
    """

    verification_start = time.perf_counter()
    llm_call_count = 0

    empty_result = {
        "verified": False,
        "reason": "",
        "verified_claims": [],
        "supported_sentences": [],
        "unsupported_sentence_ids": [],
        "verification_error_sentence_ids": [],
        "rejected_sentences": [],
    }

    if not isinstance(answer, str) or not answer.strip():
        empty_result["reason"] = "Answer is empty or invalid."
        return empty_result

    if not isinstance(sources, list) or not sources:
        empty_result["reason"] = "No valid sources provided."
        return empty_result

    # 1. Build and validate source lookup.
    source_lookup = {}

    for source in sources:
        if not isinstance(source, dict):
            empty_result["reason"] = "Invalid source metadata."
            return empty_result

        source_id = source.get("source_id")
        content = source.get("content")

        if (
            not isinstance(source_id, str)
            or not re.fullmatch(r"S[1-9]\d*", source_id)
        ):
            empty_result["reason"] = "Invalid source ID in source metadata."
            return empty_result

        if not isinstance(content, str) or not content.strip():
            empty_result["reason"] = "Source content is empty or invalid."
            return empty_result

        if source_id in source_lookup:
            empty_result["reason"] = "Duplicate source IDs found."
            return empty_result

        source_lookup[source_id] = content

    # 2. Extract factual claims.
    extraction_start = time.perf_counter()

    def split_into_claims(answer: str) -> list[dict]:
        units = []

        for line in answer.splitlines():
            pending = []

            for sentence in re.split(r"(?<=[.!?])\s+(?!\[S)", line.strip()):
                if not sentence:
                    continue

                pending.append(sentence)
                ids = list(dict.fromkeys(re.findall(r"\[(S\d+)\]", sentence)))

                # A citation also covers the uncited sentences just before it.
                if ids:
                    units.extend((s, ids) for s in pending)
                    pending = []

            units.extend((s, []) for s in pending)

        return [
            {"claim_id": i, "sentence_id": i, "sentence": s,
            "claim": s, "source_ids": ids}
            for i, (s, ids) in enumerate(units, start=1)
        ]

    claims = split_into_claims(answer)

    extraction_time = (
        time.perf_counter() - extraction_start
    ) * 1000

    logger.info(
        "LLM CLAIM EXTRACTION TIME: %.2f ms",
        extraction_time,
    )

    if not claims:
        empty_result["reason"] = "No factual claims could be extracted."

        logger.info(
            "TOTAL LLM CALLS: %d | Claim extraction only",
            llm_call_count,
        )

        return empty_result

    # 3. Validate source references.
    for item in claims:
        unknown_sources = set(item["source_ids"]) - set(source_lookup)

        if unknown_sources:
            empty_result["reason"] = "Claim contains unknown source IDs."

            logger.warning(
                "Unknown source IDs in extracted claims: %s",
                unknown_sources,
            )

            logger.info(
                "TOTAL LLM CALLS: %d",
                llm_call_count,
            )

            return empty_result

    # 4. Track all factual claims belonging to each sentence.
    sentence_claims = {}

    for item in claims:
        sentence_id = item["sentence_id"]

        if sentence_id not in sentence_claims:
            sentence_claims[sentence_id] = {
                "sentence": item["sentence"],
                "all_claims_supported": True,
                "verification_error": False,
                "supporting_source_ids": set(),
            }

    # 5. Track verification results.
    has_verification_error = False
    has_unsupported_claim = False

    total_batch_time = 0.0
    total_retry_time = 0.0
    batch_count = 0
    retry_count = 0

    # 6. Split claims into fixed-size batches.
    for start in range(
        0,
        len(claims),
        CLAIM_VERIFICATION_BATCH_SIZE,
    ):
        batch = claims[
            start:start + CLAIM_VERIFICATION_BATCH_SIZE
        ]

        batch_count += 1

        logger.info(
            "Verifying claim batch %s-%s of %s",
            start + 1,
            start + len(batch),
            len(claims),
        )

        # Initial batch verification.
        batch_start = time.perf_counter()

        llm_call_count += 1

        batch_result = verify_claims_batch(
            claims=batch,
            source_lookup=source_lookup,
        )

        batch_time = (
            time.perf_counter() - batch_start
        ) * 1000

        total_batch_time += batch_time

        logger.info(
            "LLM BATCH VERIFICATION TIME: %.2f ms | Batch: %s",
            batch_time,
            start + 1,
        )

        # 7. Retry failed batch once.
        if batch_result.get("status") != "SUCCESS":
            logger.warning(
                "Claim batch failed. Retrying once. Batch start: %s",
                start + 1,
            )

            retry_count += 1

            retry_start = time.perf_counter()

            llm_call_count += 1

            batch_result = verify_claims_batch(
                claims=batch,
                source_lookup=source_lookup,
            )

            retry_time = (
                time.perf_counter() - retry_start
            ) * 1000

            total_retry_time += retry_time

            logger.info(
                "LLM BATCH RETRY TIME: %.2f ms | Batch: %s",
                retry_time,
                start + 1,
            )

        # 8. Handle batch failure after retry.
        if batch_result.get("status") != "SUCCESS":
            logger.error(
                "Claim batch failed after retry. Batch start: %s",
                start + 1,
            )

            has_verification_error = True

            for claim_item in batch:
                sentence_id = claim_item["sentence_id"]

                sentence_claims[sentence_id][
                    "verification_error"
                ] = True

                sentence_claims[sentence_id][
                    "all_claims_supported"
                ] = False

            continue

        # 9. Process successful verification results.
        results_by_id = {
            item["claim_id"]: item
            for item in batch_result["results"]
        }

        for claim_item in batch:
            claim_id = claim_item["claim_id"]
            sentence_id = claim_item["sentence_id"]

            verification = results_by_id[claim_id]

            if not verification["supported"]:
                has_unsupported_claim = True

                sentence_claims[sentence_id][
                    "all_claims_supported"
                ] = False

                logger.warning(
                    "Unsupported claim in sentence %s: %s",
                    sentence_id,
                    claim_item["claim"],
                )

                continue

            sentence_claims[sentence_id][
                "supporting_source_ids"
            ].update(
                verification["supporting_source_ids"]
            )

    # 10. Build supported and rejected sentence collections.
    supported_sentences = []
    unsupported_sentence_ids = []
    verification_error_sentence_ids = []
    rejected_sentences = []
    verified_claims = []

    for sentence_id, sentence_data in sentence_claims.items():

        if sentence_data["verification_error"]:
            verification_error_sentence_ids.append(sentence_id)

            rejected_sentences.append({
                "sentence_id": sentence_id,
                "sentence": sentence_data["sentence"],
            })

            continue

        if not sentence_data["all_claims_supported"]:
            unsupported_sentence_ids.append(sentence_id)

            rejected_sentences.append({
                "sentence_id": sentence_id,
                "sentence": sentence_data["sentence"],
            })

            continue

        supporting_source_ids = sorted(
            sentence_data["supporting_source_ids"]
        )

        supported_sentences.append({
            "sentence_id": sentence_id,
            "sentence": sentence_data["sentence"],
            "source_ids": supporting_source_ids,
        })

    # 11. Preserve individual verified claims only when
    # their entire sentence passed verification.
    supported_sentence_ids = {
        item["sentence_id"]
        for item in supported_sentences
    }

    for item in claims:
        if item["sentence_id"] not in supported_sentence_ids:
            continue

        verified_claims.append({
            "sentence_id": item["sentence_id"],
            "claim": item["claim"],
            "source_ids": [
                source_id
                for source_id in item["source_ids"]
                if source_id in sentence_claims[
                    item["sentence_id"]
                ]["supporting_source_ids"]
            ],
        })

    # 12. Determine final verification status.
    all_sentences_supported = (
        len(supported_sentences) == len(sentence_claims)
    )

    # 13. Calculate total verification time.
    total_verification_time = (
        time.perf_counter() - verification_start
    ) * 1000

    logger.info(
        "LLM VERIFICATION SUMMARY | "
        "Total calls: %d | "
        "Claims: %d | "
        "Batches: %d | "
        "Retries: %d",
        llm_call_count,
        len(claims),
        batch_count,
        retry_count,
    )

    logger.info(
        "VERIFICATION TIMING | "
        "Extraction: %.2f ms | "
        "Batch verification: %.2f ms | "
        "Retry: %.2f ms | "
        "Total: %.2f ms",
        extraction_time,
        total_batch_time,
        total_retry_time,
        total_verification_time,
    )

    return {
        "verified": all_sentences_supported,
        "reason": (
            "All factual sentences are supported."
            if all_sentences_supported
            else "Some sentences are unsupported or could not be verified."
        ),
        "verified_claims": verified_claims,
        "supported_sentences": supported_sentences,
        "unsupported_sentence_ids": unsupported_sentence_ids,
        "verification_error_sentence_ids": verification_error_sentence_ids,
        "rejected_sentences": rejected_sentences,
    }
