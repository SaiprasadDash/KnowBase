
from uuid import UUID

from sqlalchemy import (
    select,
    func,
    exists,
    and_,
    or_,
    table,
    column,
    String,
    Boolean,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Session

from app.models import (
    Document,
    DocumentVersion,
    ChunkContent,
    DocumentVersionChunk,
)


# Lightweight SQLAlchemy table definitions for ACL tables.
users = table(
    "users",
    column("id", PG_UUID(as_uuid=True)),
    column("tenant_id", PG_UUID(as_uuid=True)),
    column("active", Boolean),
)

user_roles = table(
    "user_roles",
    column("user_id", PG_UUID(as_uuid=True)),
    column("role_id", PG_UUID(as_uuid=True)),
)

roles_table = table(
    "roles",
    column("id", PG_UUID(as_uuid=True)),
    column("name", String),
)

user_document_access = table(
    "user_document_access",
    column("document_id", PG_UUID(as_uuid=True)),
    column("user_id", PG_UUID(as_uuid=True)),
    column("permission", String),
)

role_document_access = table(
    "role_document_access",
    column("document_id", PG_UUID(as_uuid=True)),
    column("role_id", PG_UUID(as_uuid=True)),
    column("permission", String),
)


ALLOWED_PERMISSIONS = ["READ", "WRITE", "MANAGE"]


def build_document_access_filter(
    tenant_id: UUID,
    user_id: UUID,
):
    """
    Build a database-level document authorization condition.

    Access is granted when:
    1. User is an active ADMIN in their tenant.
    2. User uploaded the document.
    3. User has direct document access.
    4. One of the user's assigned roles has document access.

    All access remains tenant-restricted.
    """

    active_user = exists(
        select(1)
        .select_from(users)
        .where(
            users.c.id == user_id,
            users.c.tenant_id == tenant_id,
            users.c.active.is_(True),
        )
    )

    user_role_join = user_roles.join(
        roles_table,
        user_roles.c.role_id == roles_table.c.id,
    )

    admin_access = exists(
        select(1)
        .select_from(user_role_join)
        .where(
            user_roles.c.user_id == user_id,
            roles_table.c.name == "ADMIN",
        )
    )

    owner_access = Document.uploaded_by == user_id

    direct_access = exists(
        select(1)
        .select_from(user_document_access)
        .where(
            user_document_access.c.document_id == Document.id,
            user_document_access.c.user_id == user_id,
            user_document_access.c.permission.in_(
                ALLOWED_PERMISSIONS
            ),
        )
        .correlate(Document)
    )

    role_access_join = (
        user_roles
        .join(
            roles_table,
            user_roles.c.role_id == roles_table.c.id,
        )
        .join(
            role_document_access,
            role_document_access.c.role_id == roles_table.c.id,
        )
    )

    role_access = exists(
        select(1)
        .select_from(role_access_join)
        .where(
            user_roles.c.user_id == user_id,
            role_document_access.c.document_id == Document.id,
            role_document_access.c.permission.in_(
                ALLOWED_PERMISSIONS
            ),
        )
        .correlate(Document)
    )

    return and_(
        active_user,
        or_(
            admin_access,
            owner_access,
            direct_access,
            role_access,
        ),
    )


def search_similar_chunks(
    db: Session,
    tenant_id: UUID,
    user_id: UUID,
    roles: list[str],
    query_embedding: list[float],
    top_k: int = 5,
    chunk_type: str | None = None,
):
    """
    Retrieve authorized chunks from the latest completed
    version of each document using cosine distance.
    """

    latest_version_number = (
        select(DocumentVersion.version_number)
        .where(
            DocumentVersion.document_id == Document.id,
            DocumentVersion.processing_status == "COMPLETED",
        )
        .order_by(DocumentVersion.version_number.desc())
        .limit(1)
        .correlate(Document)
        .scalar_subquery()
    )

    distance = ChunkContent.embedding.cosine_distance(
        query_embedding
    ).label("distance")

    filters = []

    if chunk_type:
        filters.append(
            DocumentVersionChunk.metadata_["chunk_type"].astext
            == chunk_type.upper()
        )

    access_filter = build_document_access_filter(
        tenant_id=tenant_id,
        user_id=user_id,
    )

    statement = (
        select(
            ChunkContent.id.label("chunk_content_id"),
            ChunkContent.content,
            DocumentVersionChunk.chunk_index,
            DocumentVersionChunk.page_number,
            DocumentVersionChunk.metadata_,
            DocumentVersion.id.label("version_id"),
            DocumentVersion.version_number,
            Document.id.label("document_id"),
            Document.title.label("document_title"),
            Document.file_name,
            distance,
        )
        .join(
            DocumentVersionChunk,
            DocumentVersionChunk.chunk_content_id == ChunkContent.id,
        )
        .join(
            DocumentVersion,
            DocumentVersion.id == DocumentVersionChunk.document_version_id,
        )
        .join(
            Document,
            Document.id == DocumentVersion.document_id,
        )
        .where(
            ChunkContent.tenant_id == tenant_id,
            Document.tenant_id == tenant_id,
            ChunkContent.embedding.is_not(None),
            Document.status != "DELETED",
            DocumentVersion.processing_status == "COMPLETED",
            DocumentVersion.version_number == latest_version_number,
            access_filter,
            *filters,
        )
        .order_by(distance.asc())
        .limit(top_k)
    )

    return db.execute(statement).mappings().all()


def search_keyword_chunks(
    db: Session,
    tenant_id: UUID,
    user_id: UUID,
    roles: list[str],
    query: str,
    top_k: int = 20,
    chunk_type: str | None = None,
):
    """
    Retrieve authorized chunks using PostgreSQL Full-Text Search.
    """

    latest_version_number = (
        select(DocumentVersion.version_number)
        .where(
            DocumentVersion.document_id == Document.id,
            DocumentVersion.processing_status == "COMPLETED",
        )
        .order_by(DocumentVersion.version_number.desc())
        .limit(1)
        .correlate(Document)
        .scalar_subquery()
    )

    search_query = func.plainto_tsquery("english", query)

    search_vector = func.to_tsvector(
        "english",
        ChunkContent.content,
    )

    keyword_score = func.ts_rank_cd(
        search_vector,
        search_query,
    ).label("keyword_score")

    filters = []

    if chunk_type:
        filters.append(
            DocumentVersionChunk.metadata_["chunk_type"].astext
            == chunk_type.upper()
        )

    access_filter = build_document_access_filter(
        tenant_id=tenant_id,
        user_id=user_id,
    )

    statement = (
        select(
            ChunkContent.id.label("chunk_content_id"),
            ChunkContent.content,
            DocumentVersionChunk.chunk_index,
            DocumentVersionChunk.page_number,
            DocumentVersionChunk.metadata_,
            DocumentVersion.id.label("version_id"),
            DocumentVersion.version_number,
            Document.id.label("document_id"),
            Document.title.label("document_title"),
            Document.file_name,
            keyword_score,
        )
        .join(
            DocumentVersionChunk,
            DocumentVersionChunk.chunk_content_id == ChunkContent.id,
        )
        .join(
            DocumentVersion,
            DocumentVersion.id == DocumentVersionChunk.document_version_id,
        )
        .join(
            Document,
            Document.id == DocumentVersion.document_id,
        )
        .where(
            ChunkContent.tenant_id == tenant_id,
            Document.tenant_id == tenant_id,
            Document.status != "DELETED",
            DocumentVersion.processing_status == "COMPLETED",
            DocumentVersion.version_number == latest_version_number,
            search_vector.op("@@")(search_query),
            access_filter,
            *filters,
        )
        .order_by(keyword_score.desc())
        .limit(top_k)
    )

    return db.execute(statement).mappings().all()
