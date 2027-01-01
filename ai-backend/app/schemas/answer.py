
from uuid import UUID

from pydantic import BaseModel, Field

class ConversationMessage(BaseModel):
    role: str
    content: str

class AnswerGenerationRequest(BaseModel):
    tenant_id: UUID
    user_id: UUID
    roles: list[str] = Field(min_length=1)

    query: str = Field(min_length=1, max_length=5000)

    top_k: int = Field(default=5, ge=1, le=20)
    candidate_limit: int = Field(default=20, ge=1, le=100)

    chunk_type: str | None = None

    conversation_history: list[ConversationMessage] = Field(default_factory=list)


class CitationDocument(BaseModel):
    document_id: UUID
    version_id: UUID
    version_number: int
    document_title: str
    file_name: str
    chunk_index: int
    page_number: int


class AnswerCitation(BaseModel):
    source_id: str
    chunk_content_id: UUID
    quoted_text: str | None = None
    relevance_score: float | None = None
    documents: list[CitationDocument] = Field(default_factory=list)



class AnswerGenerationResponse(BaseModel):
    query: str
    answer: str
    abstained: bool
    total_sources: int
    citations: list[AnswerCitation] = Field(default_factory=list)

    model_name: str | None = None
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    latency_ms: int | None = None

