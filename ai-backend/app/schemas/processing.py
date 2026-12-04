
from uuid import UUID

from pydantic import BaseModel, Field


class DocumentProcessingRequest(BaseModel):
    tenant_id: UUID
    document_id: UUID
    version_id: UUID
    file_name: str
    file_type: str
    storage_path: str


class DocumentProcessingResponse(BaseModel):
    message: str
    document_id: UUID
    version_id: UUID
    status: str
