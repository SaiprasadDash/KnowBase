def chunk_text(
    pages: list,
    chunk_size: int = 1000,
    overlap: int = 150,
):
    if chunk_size <= 0:
        raise ValueError("Chunk size must be greater than zero")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("Overlap must be smaller than chunk size")

    chunks = []

    for page in pages:

        text = page["content"]
        page_number = page["page_number"]

        start = 0

        while start < len(text):

            end = start + chunk_size

            chunk = text[start:end]

            chunks.append({
                "content": chunk,
                "page_number": page_number
            })

            start += chunk_size - overlap

    return chunks