
from fastapi import APIRouter, BackgroundTasks, Depends, status
from app.core.internal_auth import verify_internal_api_key
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.core.storage import validate_storage_path
from app.schemas.processing import (
    DocumentProcessingRequest,
    DocumentProcessingResponse,
)

from app.services.embedding.embedding_pipeline import (
    generate_pending_embeddings,
)

from app.repositories.document_repository import (
    update_processing_status,
    find_completed_version_by_hash,
    reuse_document_version_chunks,
)

from app.services.document_processor import (
    process_and_save_document,
    calculate_file_hash,
)

from app.models import Document, DocumentVersion

router = APIRouter(
    prefix="/internal/documents",
    tags=["Document Processing"],
)



def process_document_task(request: DocumentProcessingRequest):
    db: Session = SessionLocal()

    try:
        # Step 1: Mark the version as PROCESSING.
        update_processing_status(
            db,
            request.version_id,
            "PROCESSING",
        )

        # Step 2: Validate the storage path.
        file_path = validate_storage_path(request.storage_path)

        # Step 3: Calculate SHA-256 of the complete PDF.
        file_hash = calculate_file_hash(str(file_path))

        # Step 4: Get the target document version and its tenant.
        version = db.get(DocumentVersion, request.version_id)

        if version is None:
            raise ValueError("Document version not found")

        document = db.get(Document, version.document_id)

        if document is None:
            raise ValueError("Parent document not found")

        if document.tenant_id != request.tenant_id:
            raise ValueError("Tenant ID mismatch")

        # Step 5: Search for an identical completed file.
        existing_version = find_completed_version_by_hash(
            db=db,
            tenant_id=document.tenant_id,
            content_hash=file_hash,
        )

        if existing_version is not None:

            # Step 6A: Reuse existing chunk mappings.
            total_chunks = reuse_document_version_chunks(
                db=db,
                source_version_id=existing_version.id,
                target_version_id=request.version_id,
            )

            version.content_hash = file_hash
            version.page_count = existing_version.page_count

            db.commit()

            print(
                f"Identical file detected. Reused {total_chunks} chunks "
                f"from version {existing_version.id}"
            )

        else:

            # Step 6B: Process the PDF normally.
            result = process_and_save_document(
                db=db,
                version_id=request.version_id,
                file_path=str(file_path),
            )

            version = db.get(DocumentVersion, request.version_id)
            version.content_hash = file_hash
            version.page_count = result["page_count"]

            db.commit()

            total_chunks = result["total_chunks"]

            print("No identical completed file found. Processed normally.")

        # Step 7: Generate embeddings for pending unique chunks.
        total_embeddings = generate_pending_embeddings(
            db=db,
            tenant_id=document.tenant_id,
        )

        print(
            f"Embedding generation completed. "
            f"New embeddings: {total_embeddings}"
        )

        # Step 8: Mark processing as COMPLETED.
        update_processing_status(
            db,
            request.version_id,
            "COMPLETED",
        )

        print(
            f"Document processed successfully: "
            f"{request.document_id}, "
            f"chunks: {total_chunks}"
        )

    except Exception as error:
        db.rollback()

        update_processing_status(
            db,
            request.version_id,
            "FAILED",
            str(error),
        )

        print(f"Document processing failed: {error}")

    finally:
        db.close()



@router.post(
    "/process",
    response_model=DocumentProcessingResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def process_document(
    request: DocumentProcessingRequest,
    background_tasks: BackgroundTasks,
    _: bool = Depends(verify_internal_api_key),
):
    background_tasks.add_task(process_document_task, request)

    return DocumentProcessingResponse(
        message="Document processing job accepted",
        document_id=request.document_id,
        version_id=request.version_id,
        status="PENDING",
    )
