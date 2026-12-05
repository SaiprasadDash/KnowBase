from app.services.extraction.pdf_extractor import extract_pdf_text
from app.services.cleaning.text_cleaner import clean_text
from app.services.chunking.text_chunker import chunk_text
from app.repositories.document_repository import save_document_chunks
from sqlalchemy.orm import Session
from uuid import UUID


def prepare_document(file_path: str):
    # Step 1: Extract text from PDF pages
    pages = extract_pdf_text(file_path)

    # Step 2: Clean each page
    cleaned_pages = []

    for page in pages:
        cleaned_pages.append({
            "page_number": page["page_number"],
            "content": clean_text(page["content"])
        })

    # Step 3: Split cleaned pages into chunks
    chunks = chunk_text(cleaned_pages)

    return {
        "page_count": len(pages),
        "chunks": chunks
    }

def process_and_save_document(
    db: Session,
    version_id: UUID,
    file_path: str,
):
    # Step 1: Extract, clean and chunk the document
    result = prepare_document(file_path)

    # Step 2: Save chunks in PostgreSQL
    save_document_chunks(
        db=db,
        version_id=version_id,
        chunks=result["chunks"],
    )

    return {
        "page_count": result["page_count"],
        "total_chunks": len(result["chunks"]),
    }

