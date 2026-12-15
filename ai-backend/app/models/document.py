
import uuid

from sqlalchemy import (
    Column,
    Computed,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB, TSVECTOR
from pgvector.sqlalchemy import Vector

from app.core.database import Base


class DocumentVersion(Base):
    __tablename__ = "document_versions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    document_id = Column(
        UUID(as_uuid=True),
        ForeignKey("documents.id"),
        nullable=False,
    )

    version_number = Column(Integer, nullable=False)
    content_hash = Column(String, nullable=True)
    page_count = Column(Integer, nullable=True)
    processing_status = Column(String, nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=True)
    storage_path = Column(Text, nullable=True)
    file_name = Column(String, nullable=True)
    file_type = Column(String, nullable=True)

    __table_args__ = (
        UniqueConstraint(
            "document_id",
            "version_number",
            name="document_versions_document_id_version_number_key",
        ),
    )


class ChunkContent(Base):
    __tablename__ = "chunk_contents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    tenant_id = Column(
        UUID(as_uuid=True),
        ForeignKey("tenants.id"),
        nullable=False,
    )

    content_hash = Column(String(64), nullable=False)
    content = Column(Text, nullable=False)
    search_vector = Column(
        TSVECTOR,
        Computed(
            "to_tsvector('english'::regconfig, content)",
            persisted=True,
        ),
    )
    embedding = Column(Vector(768), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "content_hash",
            name="chunk_contents_tenant_hash_key",
        ),
    )


class DocumentVersionChunk(Base):
    __tablename__ = "document_version_chunks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    document_version_id = Column(
        UUID(as_uuid=True),
        ForeignKey("document_versions.id", ondelete="CASCADE"),
        nullable=False,
    )

    chunk_content_id = Column(
        UUID(as_uuid=True),
        ForeignKey("chunk_contents.id"),
        nullable=False,
    )

    chunk_index = Column(Integer, nullable=False)
    page_number = Column(Integer, nullable=True)
    metadata_ = Column("metadata", JSONB, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        UniqueConstraint(
            "document_version_id",
            "chunk_index",
            name="document_version_chunks_version_index_key",
        ),
    )
