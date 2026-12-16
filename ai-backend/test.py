from app.core.database import SessionLocal
from app.repositories.bm25_repository import get_bm25_corpus_data, get_bm25_candidate_chunks, prepare_bm25_candidates
from app.services.bm25.bm25_service import rank_bm25_candidates
from app.repositories.retrieval_repository import search_similar_chunks
from app.services.embedding.embedding_service import generate_query_embedding
from app.services.bm25.bm25_retrieval_service import search_bm25
from uuid import UUID

db = SessionLocal()

tenant_id = "3f41eb37-3619-4f00-b3ff-94bdf72c95a8"
user_id = "ebf34977-355c-4de3-881d-64fe575cad3d"
query = "convolutional neural networks"

corpus = get_bm25_corpus_data(db, tenant_id, user_id, query)
print("Query terms:", corpus["query_terms"])
print("Total documents:", corpus["total_documents"])
print("Average document length:", corpus["average_document_length"])
print("Document frequencies:", corpus["document_frequencies"])

candidates = get_bm25_candidate_chunks(db, tenant_id, user_id, query)
print("Candidate chunks:", len(candidates))

prepared = prepare_bm25_candidates(db, candidates)

ranked = rank_bm25_candidates(
    candidates=prepared,
    query_terms=corpus["query_terms"],
    document_frequencies=corpus["document_frequencies"],
    total_documents=corpus["total_documents"],
    average_document_length=corpus["average_document_length"],
    top_k=5,
)

for index, item in enumerate(ranked, 1):
    print(index, item["chunk_content_id"], item["bm25_score"])

from app.repositories.bm25_repository import get_bm25_document_mappings

chunk_ids = [item["chunk_content_id"] for item in ranked]

mappings = get_bm25_document_mappings(
    db,
    tenant_id,
    user_id,
    chunk_ids,
)

# Group document mappings by unique chunk ID
mappings_by_chunk = {}

for item in mappings:
    chunk_id = item["chunk_content_id"]

    if chunk_id not in mappings_by_chunk:
        mappings_by_chunk[chunk_id] = []

    mappings_by_chunk[chunk_id].append(item)


# Display ranked unique chunks and their document mappings
for rank, ranked_item in enumerate(ranked, 1):
    chunk_id = ranked_item["chunk_content_id"]

    print("\n" + "=" * 80)
    print("Rank:", rank)
    print("Chunk ID:", chunk_id)
    print("BM25 Score:", ranked_item["bm25_score"])

    chunk_mappings = mappings_by_chunk.get(chunk_id, [])

    print("Document mappings:", len(chunk_mappings))

    for mapping in chunk_mappings:
        print("\n  Document:", mapping["document_title"])
        print("  Document ID:", mapping["document_id"])
        print("  Version ID:", mapping["version_id"])
        print("  Version Number:", mapping["version_number"])
        print("  File:", mapping["file_name"])
        print("  Page:", mapping["page_number"])
        print("  Chunk:", mapping["chunk_index"])
        print("  Content:", mapping["content"])

print("\n" + "=" * 80)
print("VECTOR RETRIEVAL TEST")

query_embedding = generate_query_embedding(query)

vector_results = search_similar_chunks(
    db=db,
    tenant_id=UUID(tenant_id),
    user_id=UUID(user_id),
    roles=["ADMIN"],
    query_embedding=query_embedding,
    top_k=20,
)

print("Vector results:", len(vector_results))

chunk_ids = [
    str(item["chunk_content_id"])
    for item in vector_results
]

print("Unique chunk IDs:", len(set(chunk_ids)))
print("Duplicate chunk IDs:", len(chunk_ids) - len(set(chunk_ids)))

for rank, item in enumerate(vector_results, 1):
    print("\nRank:", rank)
    print("Chunk ID:", item["chunk_content_id"])
    print("Distance:", item["distance"])
    print("Content:", item["content"][:200])


print("\n" + "=" * 80)
print("BM25 SERVICE TEST")

bm25_results = search_bm25(
    db=db,
    tenant_id=UUID(tenant_id),
    user_id=UUID(user_id),
    query=query,
    top_k=20,
)

bm25_chunk_ids = [
    str(item["chunk_content_id"])
    for item in bm25_results
]

print("BM25 results:", len(bm25_results))
print("Unique chunk IDs:", len(set(bm25_chunk_ids)))
print("Duplicate chunk IDs:", len(bm25_chunk_ids) - len(set(bm25_chunk_ids)))

for rank, item in enumerate(bm25_results, 1):
    print("\nRank:", rank)
    print("Chunk ID:", item["chunk_content_id"])
    print("BM25 Score:", item["bm25_score"])
    print("Content:", item["content"][:200])

db.close()