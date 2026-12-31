
def build_context(chunks: list[dict]) -> tuple[str, list[dict]]:
    """
    Build LLM context and source references from retrieved chunks.

    Each unique chunk receives one source ID.
    All document mappings are preserved for citations.
    """

    context_sections = []
    sources = []

    for index, chunk in enumerate(chunks, start=1):
        source_id = f"S{index}"

        document_mappings = chunk.get("document_mappings", [])

        if not document_mappings:
            continue

        source_documents = []

        for mapping in document_mappings:
            source_documents.append({
                "document_id": mapping["document_id"],
                "version_id": mapping["version_id"],
                "version_number": mapping["version_number"],
                "document_title": mapping["document_title"],
                "file_name": mapping["file_name"],
                "chunk_index": mapping["chunk_index"],
                "page_number": mapping["page_number"],
            })

        sources.append({
            "source_id": source_id,
            "chunk_content_id": chunk["chunk_content_id"],
            "content": chunk["content"],

            # Original retrieved chunk text for citation display
            "quoted_text": chunk["content"],

            # Final cross-encoder relevance score
            "relevance_score": chunk.get("reranker_score"),

            "documents": source_documents,
        })

        source_header = (
            f"[{source_id}]\n"
            f"Chunk type: {chunk.get('chunk_type', 'UNKNOWN')}\n"
        )

        context_sections.append(
            source_header + chunk["content"]
        )

    context = "\n\n".join(context_sections)

    return context, sources
