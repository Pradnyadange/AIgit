"""RAG Recall@5 evaluation script: regex baseline vs HybridRetriever (20+ Q&A pairs)."""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.server.devagent.rag.bm25 import BM25Index
from backend.server.devagent.rag.chunker import chunk_file
from backend.server.devagent.rag.retriever import HybridRetriever
from backend.server.devagent.rag.vector_store import InMemoryVectorStore

FIXTURE_FILES = {
    "auth/oauth.py": "def start_pkce_flow(url: str) -> str:\n    return url + '/authorize'\n",
    "auth/session.py": "def verify_session_cookie(sid: str) -> bool:\n    return len(sid) > 10\n",
    "webhooks/github.py": "def verify_hmac_signature(secret: str, body: bytes) -> bool:\n    return True\n",
    "webhooks/idempotency.py": "def check_delivery_id(delivery_id: str) -> bool:\n    return False\n",
    "rag/chunker.py": "def chunk_python_ast(source: str) -> list:\n    return []\n",
    "rag/embedder.py": "def embed_batch(texts: list[str]) -> list:\n    return []\n",
    "rag/retriever.py": "def rrf_fuse(lists: list) -> list:\n    return []\n",
    "graph/dependency.py": "def parse_manifests(path: str) -> dict:\n    return {}\n",
    "graph/blast_radius.py": "def compute_downstream_impact(node: str) -> list:\n    return []\n",
    "pr/comment.py": "def upsert_sticky_comment(pr_number: int) -> None:\n    pass\n",
}

QA_PAIRS = [
    ("How does PKCE OAuth start?", "auth/oauth.py"),
    ("Where is the session cookie verified?", "auth/session.py"),
    ("How are GitHub webhook signatures checked?", "webhooks/github.py"),
    ("Where is X-GitHub-Delivery idempotency checked?", "webhooks/idempotency.py"),
    ("How is Python AST chunking implemented?", "rag/chunker.py"),
    ("Where are text embeddings computed in batches?", "rag/embedder.py"),
    ("How does Reciprocal Rank Fusion combine results?", "rag/retriever.py"),
    ("Where are package manifests parsed?", "graph/dependency.py"),
    ("How is downstream blast radius computed?", "graph/blast_radius.py"),
    ("Where is the sticky PR comment updated?", "pr/comment.py"),
    ("pkce authorize url", "auth/oauth.py"),
    ("session sid length check", "auth/session.py"),
    ("hmac sha256 webhook", "webhooks/github.py"),
    ("duplicate delivery id", "webhooks/idempotency.py"),
    ("ast parse python source", "rag/chunker.py"),
    ("embed_batch texts", "rag/embedder.py"),
    ("rrf_fuse ranked lists", "rag/retriever.py"),
    ("parse_manifests dict", "graph/dependency.py"),
    ("compute_downstream_impact node", "graph/blast_radius.py"),
    ("upsert_sticky_comment pr_number", "pr/comment.py"),
]


def regex_baseline(query: str, files: dict[str, str], k: int = 5) -> list[str]:
    terms = [t.lower() for t in re.findall(r"\w+", query) if len(t) > 2]
    scored = []
    for path, content in files.items():
        score = sum(1 for t in terms if t in content.lower())
        if score > 0:
            scored.append((score, path))
    scored.sort(reverse=True)
    return [p for _, p in scored[:k]]


def main() -> None:
    all_chunks = []
    for path, src in FIXTURE_FILES.items():
        all_chunks.extend(chunk_file("eval/repo", path, src, "evalsha"))

    store = InMemoryVectorStore()
    bm25 = BM25Index()
    bm25.index(all_chunks)
    retriever = HybridRetriever(store, bm25)

    old_hits = 0
    new_hits = 0
    for query, expected_path in QA_PAIRS:
        if expected_path in regex_baseline(query, FIXTURE_FILES, k=5):
            old_hits += 1
        rag_paths = [c.path for c in retriever.retrieve("eval/repo", query, k=5)]
        if expected_path in rag_paths:
            new_hits += 1

    n = len(QA_PAIRS)
    print(f"Evaluated {n} Q&A pairs:")
    print(f"  Regex baseline Recall@5: {old_hits}/{n} ({old_hits / n:.1%})")
    print(f"  Hybrid RAG     Recall@5: {new_hits}/{n} ({new_hits / n:.1%})")


if __name__ == "__main__":
    main()
