"""Local sentence-transformers embedder (BAAI/bge-small-en-v1.5)."""
from __future__ import annotations

from typing import Any

from ..config import get_settings


class LocalEmbedder:
    """Lazy-loaded singleton wrapper around SentenceTransformer."""

    _instance: LocalEmbedder | None = None

    def __init__(self, model_name: str | None = None) -> None:
        self.model_name = model_name or get_settings().EMBEDDING_MODEL
        self._model: Any = None

    @classmethod
    def get_instance(cls) -> LocalEmbedder:
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def _load(self) -> Any:
        if self._model is None:
            from sentence_transformers import SentenceTransformer  # type: ignore[import-untyped]

            self._model = SentenceTransformer(self.model_name)
        return self._model

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        model = self._load()
        vectors = model.encode(texts, normalize_embeddings=True)
        return [v.tolist() for v in vectors]
