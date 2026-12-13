"""Standalone VectorStore interface (ChromaDB / InMemory / FAISS swappable)."""
from __future__ import annotations

import math
from abc import ABC, abstractmethod
from typing import Any

from .chunker import CodeChunk


class VectorStore(ABC):
    """Abstract vector store interface for DevAgent."""

    @abstractmethod
    def upsert_chunks(self, repo: str, chunks: list[CodeChunk], embeddings: list[list[float]]) -> None:
        """Insert or update chunks with their embeddings."""

    @abstractmethod
    def delete_by_path(self, repo: str, path: str) -> None:
        """Delete all vectors belonging to *path* in *repo*."""

    @abstractmethod
    def search_vector(self, repo: str, query_embedding: list[float], k: int = 5) -> list[CodeChunk]:
        """Return top-k chunks by vector similarity."""


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1e-9
    nb = math.sqrt(sum(y * y for y in b)) or 1e-9
    return dot / (na * nb)


class InMemoryVectorStore(VectorStore):
    """In-memory VectorStore implementation (used in tests and lightweight dev)."""

    def __init__(self) -> None:
        self._store: dict[str, list[tuple[CodeChunk, list[float]]]] = {}

    def upsert_chunks(self, repo: str, chunks: list[CodeChunk], embeddings: list[list[float]]) -> None:
        bucket = self._store.setdefault(repo, [])
        existing_hashes = {c.content_hash: i for i, (c, _) in enumerate(bucket)}
        for chunk, emb in zip(chunks, embeddings):
            if chunk.content_hash in existing_hashes:
                bucket[existing_hashes[chunk.content_hash]] = (chunk, emb)
            else:
                bucket.append((chunk, emb))

    def delete_by_path(self, repo: str, path: str) -> None:
        if repo in self._store:
            self._store[repo] = [(c, e) for c, e in self._store[repo] if c.path != path]

    def search_vector(self, repo: str, query_embedding: list[float], k: int = 5) -> list[CodeChunk]:
        bucket = self._store.get(repo, [])
        scored = sorted(bucket, key=lambda item: _cosine(query_embedding, item[1]), reverse=True)
        return [c for c, _ in scored[:k]]


class ChromaDBStore(VectorStore):
    """ChromaDB implementation (one collection per repo)."""

    def __init__(self, host: str = "localhost", port: int = 8002) -> None:
        import chromadb  # type: ignore[import-untyped]

        self._client = chromadb.HttpClient(host=host, port=port)

    def _col(self, repo: str) -> Any:
        safe_name = "devagent_" + repo.replace("/", "_").replace("-", "_")
        return self._client.get_or_create_collection(name=safe_name)

    def upsert_chunks(self, repo: str, chunks: list[CodeChunk], embeddings: list[list[float]]) -> None:
        if not chunks:
            return
        col = self._col(repo)
        col.upsert(
            ids=[f"{c.path}:{c.start_line}:{c.content_hash}" for c in chunks],
            embeddings=embeddings,
            documents=[c.text for c in chunks],
            metadatas=[
                {
                    "repo": c.repo,
                    "path": c.path,
                    "language": c.language,
                    "symbol": c.symbol,
                    "start_line": c.start_line,
                    "end_line": c.end_line,
                    "commit_sha": c.commit_sha,
                    "content_hash": c.content_hash,
                }
                for c in chunks
            ],
        )

    def delete_by_path(self, repo: str, path: str) -> None:
        self._col(repo).delete(where={"path": path})

    def search_vector(self, repo: str, query_embedding: list[float], k: int = 5) -> list[CodeChunk]:
        res = self._col(repo).query(query_embeddings=[query_embedding], n_results=k)
        docs = res.get("documents", [[]])[0]
        metas = res.get("metadatas", [[]])[0]
        return [
            CodeChunk(
                repo=m["repo"],
                path=m["path"],
                language=m["language"],
                symbol=m["symbol"],
                start_line=int(m["start_line"]),
                end_line=int(m["end_line"]),
                commit_sha=m["commit_sha"],
                content_hash=m["content_hash"],
                text=doc,
            )
            for doc, m in zip(docs, metas)
        ]
