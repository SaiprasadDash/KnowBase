# KnowBase – Enterprise RAG Knowledge Assistant

KnowBase is an AI-powered enterprise knowledge assistant that enables organizations to securely search internal documents and receive natural-language answers grounded in retrieved evidence.

The platform combines a Spring Boot business backend, a Python FastAPI AI backend, PostgreSQL with pgvector, Redis, hybrid retrieval, reranking, and Groq-powered answer generation. Answers can include source-document and page-level citations, while retrieval applies tenant and document-permission filters.

## Project Status

**Current milestone: Phases 1–9 implemented; Phase 9 core APIs manually verified.**

| Phase | Development Area | Status |
|---|---|---|
| 1 | Project Foundation & Database Setup | Completed |
| 2 | Backend Project Setup | Completed |
| 3 | Authentication & Authorization | Completed |
| 4 | Document Management | Completed |
| 5 | Document Processing Pipeline | Completed |
| 6 | Embedding Generation | Completed |
| 7 | RAG Retrieval Pipeline | Completed |
| 8 | LLM & Answer Generation | Completed |
| 9 | Citation & Chat System | Completed |
| 10 | Enterprise Security | In progress / further hardening |
| 11 | Frontend Development | Planned |
| 12 | Evaluation Framework | Planned |
| 13 | Feedback & Observability | Planned |
| 14 | Advanced RAG & LangGraph | Planned |
| 15 | Testing & Quality Assurance | Planned |
| 16 | Docker & Deployment | Planned |
| 17 | Production Readiness | Planned |

Phase completion reflects the current development implementation and local verification; it does not mean the platform is production-ready.

## Core Capabilities

### Authentication and authorization
- User registration and login with password hashing.
- JWT-based authentication and Spring Security.
- Role-based access control (RBAC).
- Multi-tenant data model and tenant-aware access.
- Active-user checks and secured API endpoints.

### Document management and processing
- Document upload, validation, storage, metadata, versioning, status tracking, and deletion.
- PDF text extraction using PyMuPDF.
- Text cleaning and table extraction.
- Chunking with configurable size and overlap.
- Page-number and chunk metadata preservation.
- Separate handling of text and table chunks.

### Embeddings and deduplication
- Embeddings generated with `BAAI/bge-base-en-v1.5`.
- 768-dimensional vectors stored using pgvector.
- Batch embedding generation.
- Reusable chunk content and embeddings.
- Separate document/version mappings so identical uploads can remain separate document records while sharing reusable chunk content.

### Hybrid retrieval
KnowBase combines semantic and keyword retrieval:
- pgvector cosine-similarity search.
- PostgreSQL Full-Text Search with custom Okapi BM25 scoring.
- Reciprocal Rank Fusion (RRF) to combine candidate rankings.
- Cross-encoder reranking.
- TEXT/TABLE chunk-type filtering.
- Tenant, document-permission, document-version, and metadata filtering.

Current retrieval configuration includes a chunk size of 1,000 characters/tokens as configured by the processing pipeline, 150 overlap, 768-dimensional embeddings, RRF k=60, BM25 k1=1.5 and b=0.75, and configurable top-K/candidate limits.

### Answer generation
- Groq LLM integration using `openai/gpt-oss-120b`.
- Retrieved document context supplied to the model.
- Context-grounded answer generation.
- Abstention when the available documents do not provide sufficient evidence.
- Conversation history passed for follow-up question understanding; document retrieval remains the source of factual evidence.

### Chat and citations
- Create, list, retrieve, close, and delete chat sessions.
- Send messages and retrieve persisted conversation history.
- Follow-up questions using conversation context.
- Assistant responses include source citations with document details, page numbers, chunk information, and quoted source text where available.
- Session ownership checks prevent users from accessing another user's sessions or messages.
- Closed sessions reject new messages.
- Deleting a session cascades to its messages and citations while preserving the underlying document chunks.

## Architecture

KnowBase is divided into frontend, business backend, and AI backend services.

| Component | Technology | Responsibility |
|---|---|---|
| Frontend | React + Vite | User interface (planned) |
| Business backend | Java + Spring Boot | Authentication, authorization, chat, document APIs, and business logic |
| AI backend | Python + FastAPI | Document processing, embeddings, retrieval, and answer generation |
| Database | PostgreSQL | Application and document data |
| Vector search | pgvector | Vector storage and similarity search |
| Keyword search | PostgreSQL Full-Text Search | Keyword candidate retrieval and BM25 |
| Cache | Redis | Caching and temporary data management |
| Embeddings | FastEmbed, BAAI/bge-base-en-v1.5 | Text embeddings |
| Reranker | Cross-encoder, Xenova/ms-marco-MiniLM-L-6-v2 | Candidate reranking |
| LLM | Groq, openai/gpt-oss-120b | Context-grounded answer generation |

### Service communication

- Spring Boot backend: `http://localhost:8080`
- FastAPI AI backend: `http://localhost:8001`
- PostgreSQL database: `enterprise_rag`
- Redis: `localhost:6379`

The Spring Boot service handles user-facing application APIs and authorization. It communicates with the FastAPI service for AI operations. The AI backend performs document processing and retrieval, while PostgreSQL/pgvector stores application data, chunk content, and embeddings.

## Retrieval Pipeline

1. Receive the user's question.
2. Use conversation history, when available, to understand and rewrite follow-up questions into standalone retrieval queries.
3. Generate a query embedding.
4. Retrieve candidates using vector similarity and PostgreSQL keyword/BM25 search.
5. Combine rankings using Reciprocal Rank Fusion.
6. Rerank candidates using a cross-encoder.
7. Apply tenant and document-permission constraints and prepare authorized source context.
8. Send the retrieved context to the LLM.
9. Return an evidence-grounded answer with source citations, or abstain when evidence is insufficient.
10. For chat requests, persist user and assistant messages and citation metadata.

## API and Local Development

### Prerequisites
- Java JDK compatible with the Spring Boot project.
- Maven.
- Python and a virtual environment.
- PostgreSQL with the pgvector extension.
- Redis.
- Node.js and npm for the future React frontend.

### Run the Spring Boot backend

From Windows Command Prompt:

```cmd
cd E:\WORK\KB\backend
mvn spring-boot:run
```

### Run the FastAPI AI backend

Activate the project's Python virtual environment, then run the FastAPI application using the entry point and command configured in the AI backend.

### Configuration
Configure database, Redis, JWT, internal service authentication, storage, and Groq credentials through environment variables and local environment files. Use `.env.example` as a reference where provided. Do not commit real credentials or secrets.

### API testing
Postman is used for manual API verification during development. The main local service ports are 8080 (Spring Boot) and 8001 (FastAPI).

## Security

Implemented security controls include:
- JWT authentication and RBAC.
- Tenant-aware data access.
- Document-level user and role permissions.
- Permission-aware vector and keyword retrieval.
- Active-user validation.
- Chat-session ownership checks.
- Isolation of chat history by session and owner.

Further work remains for Phase 10 and production readiness, including a broader security review, API rate limiting, audit logging, and additional validation of authorization boundaries.

## Roadmap

### Phase 10 – Enterprise Security
- Complete document-level permission and tenant-isolation review.
- Validate secure retrieval across roles and tenants.
- API rate limiting.
- Audit logging.

### Phase 11 – Frontend Development
- React + Vite application.
- Login and registration.
- Dashboard and document management.
- Document upload interface.
- Chat interface, chat history, and citation display.

### Phase 12 – Evaluation Framework
- Golden evaluation dataset and evaluation APIs.
- RAGAS integration.
- Faithfulness, answer relevancy, context precision, and context recall.
- Persist evaluation results and support manual/automated evaluation.

### Phase 13 – Feedback & Observability
- User feedback.
- Langfuse integration and RAG pipeline tracing.
- Latency and token-usage monitoring.
- Error monitoring.

### Phase 14 – Advanced RAG & LangGraph
- Query rewriting and multi-query retrieval.
- Conditional retrieval and retrieval retries.
- Agentic RAG workflows.
- Multi-document reasoning and LangGraph orchestration.

### Phase 15 – Testing & Quality Assurance
- Unit, integration, and API testing.
- Retrieval and security testing.
- Performance testing.
- RAG regression testing.

### Phase 16 – Docker & Deployment
- Dockerize Spring Boot, FastAPI, and React.
- PostgreSQL/pgvector and Redis containers.
- Docker Compose.
- Cloud deployment and secrets management.
- CI/CD with GitHub Actions.

### Phase 17 – Production Readiness
- Database backups.
- Logging and monitoring.
- Scaling, optimization, and caching.
- Background processing.
- Production security review.
- Technical documentation.

## Technology Stack

| Category | Technology |
|---|---|
| Business backend | Java, Spring Boot, Spring Security |
| AI backend | Python, FastAPI |
| Frontend | React, Vite (planned) |
| Database | PostgreSQL |
| Vector extension | pgvector |
| Cache | Redis |
| ORM / data access | Spring Data JPA, SQLAlchemy |
| Authentication | JWT |
| Document parsing | PyMuPDF |
| Embeddings | FastEmbed, BAAI/bge-base-en-v1.5 |
| Keyword retrieval | PostgreSQL Full-Text Search, BM25 |
| Ranking | Reciprocal Rank Fusion |
| Reranking | Xenova/ms-marco-MiniLM-L-6-v2 |
| LLM | Groq, openai/gpt-oss-120b |
| Evaluation | RAGAS (planned) |
| Observability | Langfuse (planned) |
| Advanced orchestration | LangGraph (planned) |
| API testing | Postman |
| Version control | Git, GitHub |

## Current Milestone

**Completed:** Core RAG pipeline, LLM answer generation, chat sessions, conversation history, persisted messages, and source citations.

**Next milestone:** Phase 10 – complete enterprise security hardening, then proceed to frontend development.
