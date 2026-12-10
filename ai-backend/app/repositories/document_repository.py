
from uuid import UUID

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.models import Document, DocumentVersion, DocumentChunk



def update_processing_status(
    db: Session,
    version_id: UUID,
    status: str,
    error_message: str = None,
):
    version = db.get(DocumentVersion, version_id)

    if version is None:
        return False

    version.processing_status = status
    version.error_message = error_message

    # Find the latest version of this document.
    latest_version = (
        db.query(DocumentVersion)
        .filter(DocumentVersion.document_id == version.document_id)
        .order_by(DocumentVersion.version_number.desc())
        .first()
    )

    # Update the parent document only for its latest version.
    print(f"DEBUG: Latest version ID: {latest_version.id if latest_version else None}")
    print(f"DEBUG: Current version ID: {version.id}")

    if latest_version and latest_version.id == version.id:
        document = db.get(Document, version.document_id)

        if document is not None:
            print(f"DEBUG: Parent status before update: {document.status}")

            if document.status != "DELETED":
                document.status = status

            print(f"DEBUG: Parent status after update: {document.status}")
        else:
            print("DEBUG: Parent document not found")
    else:
        print("DEBUG: Current version is not the latest version")

    db.commit()
    db.refresh(version)

    return True



def delete_document_chunks_without_commit(
    db: Session,
    version_id: UUID,
):
    statement = delete(DocumentChunk).where(
        DocumentChunk.document_version_id == version_id
    )

    db.execute(statement)


def save_document_chunks(
    db: Session,
    version_id: UUID,
    chunks: list,
):
    try:
        # Delete existing chunks for this document version.
        delete_document_chunks_without_commit(db, version_id)

        # Insert the newly generated chunks.
        for index, chunk in enumerate(chunks):
            document_chunk = DocumentChunk(
                document_version_id=version_id,
                chunk_index=index,
                content=chunk["content"],
                page_number=chunk["page_number"],
                metadata_=chunk.get("metadata"),
            )

            db.add(document_chunk)

        # Commit deletion and insertion together.
        db.commit()

    except Exception:
        db.rollback()
        raise


def delete_document_chunks(
    db: Session,
    version_id: UUID,
):
    statement = delete(DocumentChunk).where(
        DocumentChunk.document_version_id == version_id
    )

    db.execute(statement)
    db.commit()