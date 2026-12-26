# KnowBase – Enterprise RAG Knowledge Assistant

KnowBase is an AI-powered enterprise knowledge assistant designed to help organizations securely access, understand, and retrieve information from their internal documents using natural language.

It uses a Retrieval-Augmented Generation (RAG) architecture to retrieve relevant information from organizational documents and generate context-aware answers with source citations and page references.

The project combines **Java Spring Boot, Python FastAPI, PostgreSQL, pgvector, Redis, and modern AI retrieval techniques** to build a secure, scalable enterprise knowledge platform.

## Project Progress

**Current development status: Phase 7 completed – Hybrid RAG Retrieval Pipeline**

| Phase | Development Area | Status |
|---|---|---|
| 1 | Project Foundation & Database Setup | Completed |
| 2 | Backend Project Setup | Completed |
| 3 | Authentication & Authorization | Completed |
| 4 | Document Management | Completed |
| 5 | Document Processing Pipeline | Completed |
| 6 | Embedding Generation | Completed |
| 7 | RAG Retrieval Pipeline | Completed |
| 8 | LLM & Answer Generation | Next |
| 9 | Citation & Chat System | Planned |
| 10 | Enterprise Security | Planned / Further hardening |
| 11 | Frontend Development | Planned |
| 12 | Evaluation Framework | Planned |
| 13 | Feedback & Observability | Planned |
| 14 | Advanced RAG & LangGraph | Planned |
| 15 | Testing & Quality Assurance | Planned |
| 16 | Docker & Deployment | Planned |
| 17 | Production Readiness | Planned |

## Problem Statement

Organizations store large amounts of information across documents such as:

- Company policies and employee handbooks
- Technical documentation
- Standard Operating Procedures (SOPs)
- Project reports and business documents
- Internal guidelines and knowledge bases

As this information grows, employees face several challenges:

1. **Difficult information discovery:** Finding specific information in large collections of documents is time-consuming.
2. **Manual document searching:** Employees often need to open multiple documents and search through pages to find relevant information.
3. **Fragmented knowledge:** Important organizational knowledge is distributed across different files and document formats.
4. **Inconsistent answers:** Different employees may interpret the same documentation differently.
5. **Lack of traceability:** Traditional AI chatbots may generate answers without showing where the information came from.
6. **Data security concerns:** Enterprise documents must only be accessible to authorized users.

Traditional keyword-based search cannot fully understand the meaning and context behind natural-language questions.

## Proposed Solution

KnowBase addresses these challenges through an enterprise-grade Retrieval-Augmented Generation architecture.

Instead of relying only on information stored inside an AI model, KnowBase retrieves relevant information from an organization's own documents and uses that information as context for answer generation.

Users can upload documents, which are processed into searchable content and vector embeddings. When a user submits a question, the retrieval pipeline searches for relevant document chunks using semantic and keyword-based techniques.

The retrieved information is then prepared for an LLM to generate evidence-grounded answers.

## How KnowBase Works

The planned end-to-end workflow consists of:

1. **Document Upload:** Users upload company documents such as PDFs and other supported file formats.
2. **Document Processing:** The AI backend extracts text, headings, tables, and page information.
3. **Text Chunking:** Extracted content is divided into smaller chunks while preserving document metadata.
4. **Embedding Generation:** An embedding model converts text chunks into numerical vector representations.
5. **Vector Storage:** Embeddings are stored in PostgreSQL using pgvector.
6. **Hybrid Retrieval:** User questions are processed using semantic vector search and PostgreSQL-based BM25 keyword retrieval.
7. **Reciprocal Rank Fusion:** Results from different retrieval methods are combined using RRF.
8. **Cross-Encoder Reranking:** Retrieved candidates are reranked according to their relevance to the user's question.
9. **Answer Generation:** The retrieved context is passed to an LLM to generate a grounded response.
10. **Source Citations:** Answers will include references to the original documents and relevant page numbers.

The retrieval pipeline is implemented. LLM-based answer generation and the complete chat experience are part of the upcoming development phases.

## System Architecture

KnowBase follows a modular architecture with separate frontend, business backend, and AI backend services.

| Component | Technology | Responsibility |
|---|---|---|
| Frontend | React + Vite | User interface and document/chat interactions |
| Backend | Java 21 + Spring Boot | Authentication, authorization, APIs, and business logic |
| AI Backend | Python + FastAPI | Document processing, embeddings, and retrieval |
| Database | PostgreSQL | Persistent application and document data |
| Vector Search | pgvector | Embedding storage and similarity search |
| Keyword Search | PostgreSQL Full-Text Search | Keyword candidate retrieval for BM25 |
| Cache | Redis | Caching and temporary data management |
| Embedding Model | BAAI/bge-base-en-v1.5 | Text embedding generation |
| Reranker | Cross-Encoder | Relevance-based candidate reranking |
| LLM Integration | Groq (planned) | Context-grounded answer generation |
| Evaluation | RAGAS (planned) | Retrieval and answer quality evaluation |
| Observability | Langfuse (planned) | RAG pipeline tracing and monitoring |
| Advanced Orchestration | LangGraph (planned) | Conditional and agentic RAG workflows |

### Architecture Overview

```text
                       USER
                         |
                         v
                  REACT FRONTEND
                    (Planned)
                         |
                         v
              JAVA SPRING BOOT BACKEND
                    (Port 8080)
                         |
               +---------+---------+
               |                   |
               v                   v
          PostgreSQL          PYTHON FASTAPI
          + pgvector             AI BACKEND
               ^                (Port 8001)
               |                   |
               |          +--------+---------+
               |          |        |         |
               |          v        v         v
               |       Document Embedding Retrieval
               |       Processing Generation Pipeline
               |          |        |         |
               +----------+--------+---------+
                         |
                         v
                  HYBRID RETRIEVAL
                         |
                +--------+--------+
                |        |        |
                v        v        v
              Vector   BM25     RRF
              Search   Search  Fusion
                |        |        |
                +--------+--------+
                         |
                         v
                  CROSS-ENCODER
                    RERANKING
                         |
                         v
                 RETRIEVED CONTEXT
                         |
                         v
                   GROQ LLM
                    (Next)
                         |
                         v
                ANSWER WITH CITATIONS
```

## Implemented Features

### 1. Backend Infrastructure

- Spring Boot backend for enterprise business logic.
- Python FastAPI backend for AI and retrieval operations.
- PostgreSQL database integration.
- pgvector extension for vector storage and similarity search.
- Redis configuration.
- Communication between Java and Python backends.

### 2. Authentication and Authorization

- User registration and login.
- Password hashing.
- JWT-based authentication.
- Role-Based Access Control (RBAC).
- Multi-tenant architecture.
- Secure API endpoints.

### 3. Document Management

- Document upload API.
- File validation.
- Document storage.
- Document metadata management.
- Document versioning.
- Document status tracking.
- Document deletion support.

### 4. Document Processing Pipeline

- PDF text extraction using PyMuPDF.
- Text cleaning and preprocessing.
- Table extraction and cleaning.
- Text chunking with configurable chunk size and overlap.
- Page number preservation.
- Chunk metadata storage.
- Separate text and table chunk handling.

### 5. Embedding Generation

- Embedding generation using `BAAI/bge-base-en-v1.5`.
- 768-dimensional embeddings.
- Vector storage using pgvector.
- Batch embedding generation.
- Reuse of existing chunk content and compatible embeddings.
- Document-version-to-chunk mapping.
- Deduplication of identical chunk content and embeddings.

Each uploaded document remains a separate document record, even when its content is identical to another upload. Shared chunk content and embeddings can be reused while maintaining separate document and version mappings.

### 6. Hybrid RAG Retrieval Pipeline

The retrieval pipeline combines multiple retrieval strategies to improve search relevance.

**Vector Search**
- Semantic similarity search using pgvector.
- Cosine distance-based retrieval.
- Tenant and document permission filtering.
- Unique chunk retrieval.

**BM25 Keyword Search**
- PostgreSQL Full-Text Search for keyword candidate retrieval.
- GIN-index-supported full-text search.
- Custom Okapi BM25 scoring.
- Term frequency and document frequency statistics.
- Document length normalization.
- Query term normalization.
- Authorized corpus statistics.

**Hybrid Retrieval**
- Combines vector and BM25 candidates.
- Reciprocal Rank Fusion (RRF).
- Unique chunk-level rank fusion.
- Document mapping expansion after reranking.

**Cross-Encoder Reranking**
- Reranks retrieved candidates based on query relevance.
- Configurable reranking candidate limit.
- Top-K result selection.

**Metadata Filtering**
- TEXT and TABLE chunk filtering.
- Document and version metadata preservation.
- Page-level metadata.
- Latest completed document-version filtering.

## Retrieval Performance

The hybrid retrieval pipeline has been optimized and tested locally through Postman.

Example query:

`convolutional neural networks`

| Test | HTTP Status | Response Time |
|---|---|---:|
| Request 1 | 200 OK | 408 ms |
| Request 2 | 200 OK | 277 ms |
| Request 3 | 200 OK | 265 ms |
| **Average** | **200 OK** | **316.7 ms** |

**Average measured response time: approximately 317 ms.**

These are three consecutive local measurements, not a production load-test benchmark or a p95 latency guarantee.

## Enterprise Security

Security is a fundamental part of KnowBase.

Implemented security capabilities include:

- JWT-based authentication.
- Role-Based Access Control (RBAC).
- Multi-tenant data isolation.
- Document ownership checks.
- Direct user-to-document permissions.
- Role-based document permissions.
- Permission-aware vector retrieval.
- Permission-aware BM25 retrieval.
- Tenant filtering during retrieval.
- Inactive-user access prevention.

The retrieval pipeline applies authorization filters before returning document content. This prevents unauthorized document chunks from being included in the retrieved context.

Additional production security hardening, rate limiting, and audit logging remain part of the roadmap.

## Upcoming Development

### Phase 8 – LLM & Answer Generation

- Groq LLM integration.
- Prompt construction.
- Retrieved-context injection.
- Context-grounded answer generation.
- Hallucination reduction.
- Abstention when supporting evidence is insufficient.

### Phase 9 – Citation & Chat System

- Chat session APIs.
- Conversation history.
- Message persistence.
- Source citations.
- Page-level references.
- Follow-up questions.

### Phase 10 – Enterprise Security

- Additional document-level security hardening.
- Secure retrieval validation.
- API rate limiting.
- Audit logging.

### Phase 11 – Frontend Development

- React + Vite setup.
- Login and registration.
- Dashboard.
- Document upload interface.
- Document management.
- Chat interface.
- Citation display.
- Chat history.

### Phase 12 – Evaluation Framework

- Golden evaluation dataset.
- RAGAS integration.
- Faithfulness.
- Answer relevancy.
- Context precision.
- Context recall.
- Evaluation APIs and result storage.
- Manual and automated evaluation.

### Phase 13 – Feedback & Observability

- User feedback system.
- RAG pipeline tracing.
- Langfuse integration.
- Latency monitoring.
- Token usage tracking.
- Error monitoring.

### Phase 14 – Advanced RAG & LangGraph

- Query rewriting.
- Multi-query retrieval.
- Conditional retrieval.
- Retrieval retries.
- Agentic RAG workflows.
- Multi-document reasoning.
- LangGraph orchestration.

### Phase 15 – Testing & Quality Assurance

- Unit testing.
- Integration testing.
- API testing.
- Retrieval testing.
- Security testing.
- Performance testing.
- RAG regression testing.

### Phase 16 – Docker & Deployment

- Dockerize Spring Boot backend.
- Dockerize FastAPI AI backend.
- Dockerize React frontend.
- PostgreSQL and pgvector container.
- Redis container.
- Docker Compose.
- Cloud deployment.
- Environment and secrets management.
- CI/CD using GitHub Actions.

### Phase 17 – Production Readiness

- Database backups.
- Logging and monitoring.
- Scaling and optimization.
- Caching.
- Background processing.
- Production security review.
- Technical documentation.

## Technology Stack

| Category | Technology |
|---|---|
| Backend | Java 21, Spring Boot |
| AI Backend | Python, FastAPI |
| Frontend | React, Vite |
| Database | PostgreSQL |
| Vector Database Extension | pgvector |
| Cache | Redis |
| ORM / Database Access | SQLAlchemy, Spring Data JPA |
| Authentication | JWT, Spring Security |
| Document Parsing | PyMuPDF |
| Embeddings | FastEmbed, BAAI/bge-base-en-v1.5 |
| Keyword Retrieval | PostgreSQL Full-Text Search |
| Ranking | BM25, Reciprocal Rank Fusion |
| Reranking | Cross-Encoder |
| LLM | Groq (planned) |
| Evaluation | RAGAS (planned) |
| Observability | Langfuse (planned) |
| Advanced RAG | LangGraph (planned) |
| API Testing | Postman |
| Version Control | Git, GitHub |

## Expected Outcome

KnowBase aims to provide organizations with a centralized, secure, and intelligent way to access their internal knowledge.

By combining document processing, semantic search, BM25 keyword retrieval, hybrid ranking, and Large Language Models, the platform transforms static organizational documents into an interactive knowledge system.

The primary objective is to make enterprise knowledge **searchable, accessible, explainable, and secure**.

---

**Current Milestone:** Hybrid RAG Retrieval Pipeline Completed

**Next Milestone:** Groq Integration and Context-Grounded Answer Generation.
