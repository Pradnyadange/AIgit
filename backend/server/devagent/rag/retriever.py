"""Hybrid BM25 + Vector retriever with Reciprocal Rank Fusion (RRF)."""
from __future__ import annotations

from .bm25 import BM25Index
from .chunker import CodeChunk
from .vector_store import VectorStore


def rrf_fuse(
    ranked_lists: list[list[CodeChunk]],
    *,
    k: int = 5,
    rrf_k: int = 60,
) -> list[CodeChunk]:
    """Fuse multiple ranked chunk lists using Reciprocal Rank Fusion."""
    scores: dict[str, float] = {}
    by_id: dict[str, CodeChunk] = {}
    for lst in ranked_lists:
        for rank, chunk in enumerate(lst, start=1):
            cid = f"{chunk.path}:{chunk.start_line}:{chunk.content_hash}"
            by_id[cid] = chunk
            scores[cid] = scores.get(cid, 0.0) + 1.0 / (rrf_k + rank)
    ordered = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    return [by_id[cid] for cid, _ in ordered[:k]]


class HybridRetriever:
    """Combines VectorStore similarity search with BM25 via RRF."""

    def __init__(self, vector_store: VectorStore, bm25: BM25Index) -> None:
        self.vector_store = vector_store
        self.bm25 = bm25

    def retrieve(
        self,
        repo: str,
        query: str,
        query_embedding: list[float] | None = None,
        *,
        k: int = 5,
    ) -> list[CodeChunk]:
        bm25_hits = self.bm25.search(query, k=k * 2)
        vec_hits = (
            self.vector_store.search_vector(repo, query_embedding, k=k * 2)
            if query_embedding is not None
            else []
        )
        return rrf_fuse([bm25_hits, vec_hits], k=k)
