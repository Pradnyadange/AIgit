"""Phase 3b tests for VectorStore, BM25, and HybridRetriever (RRF)."""
from __future__ import annotations

from backend.server.devagent.rag.bm25 import BM25Index
from backend.server.devagent.rag.chunker import chunk_file
from backend.server.devagent.rag.retriever import HybridRetriever
from backend.server.devagent.rag.vector_store import InMemoryVectorStore


def test_hybrid_retriever_recall_and_delete():
    code_auth = "def verify_jwt_token(token: str) -> bool:\n    return token.startswith('eyJ')\n"
    code_db = "def connect_postgres(url: str):\n    return url\n"

    chunks = chunk_file("alice/demo", "auth.py", code_auth, "sha1") + chunk_file(
        "alice/demo", "db.py", code_db, "sha1"
    )
    store = InMemoryVectorStore()
    # Deterministic dummy embeddings
    embs = [[1.0, 0.0] if "jwt" in c.text else [0.0, 1.0] for c in chunks]
    store.upsert_chunks("alice/demo", chunks, embs)

    bm25 = BM25Index()
    bm25.index(chunks)

    retriever = HybridRetriever(store, bm25)
    hits = retriever.retrieve("alice/demo", "verify jwt token", query_embedding=[1.0, 0.0], k=2)
    assert len(hits) >= 1
    assert hits[0].path == "auth.py"
    assert hits[0].start_line == 1

    store.delete_by_path("alice/demo", "auth.py")
    vec_after = store.search_vector("alice/demo", [1.0, 0.0], k=5)
    assert all(c.path != "auth.py" for c in vec_after)
