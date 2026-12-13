"""In-memory BM25 lexical index for hybrid retrieval."""
from __future__ import annotations

import math
import re
from collections import Counter

from .chunker import CodeChunk


def _tokenize(text: str) -> list[str]:
    return [t.lower() for t in re.findall(r"\w+", text) if len(t) > 1]


class BM25Index:
    """Simple BM25Okapi scorer over CodeChunk objects."""

    def __init__(self, k1: float = 1.5, b: float = 0.75) -> None:
        self.k1 = k1
        self.b = b
        self._chunks: list[CodeChunk] = []
        self._doc_freqs: list[Counter[str]] = []
        self._idf: dict[str, float] = {}
        self._avgdl: float = 1.0

    def index(self, chunks: list[CodeChunk]) -> None:
        self._chunks = list(chunks)
        self._doc_freqs = [_tokenize(f"{c.symbol} {c.path} {c.text}") for c in chunks]
        counters = [Counter(tokens) for tokens in self._doc_freqs]
        self._doc_freqs = counters  # type: ignore[assignment]
        n = len(chunks) or 1
        self._avgdl = sum(sum(c.values()) for c in counters) / n or 1.0
        df: Counter[str] = Counter()
        for c in counters:
            for term in c:
                df[term] += 1
        self._idf = {
            term: math.log((n - freq + 0.5) / (freq + 0.5) + 1.0)
            for term, freq in df.items()
        }

    def search(self, query: str, k: int = 5) -> list[CodeChunk]:
        if not self._chunks:
            return []
        q_terms = _tokenize(query)
        scores: list[tuple[float, int]] = []
        for idx, doc_tf in enumerate(self._doc_freqs):
            dl = sum(doc_tf.values()) or 1
            score = 0.0
            for term in q_terms:
                if term not in doc_tf:
                    continue
                tf = doc_tf[term]
                idf = self._idf.get(term, 0.0)
                denom = tf + self.k1 * (1.0 - self.b + self.b * dl / self._avgdl)
                score += idf * (tf * (self.k1 + 1.0)) / denom
            scores.append((score, idx))
        scores.sort(key=lambda x: x[0], reverse=True)
        return [self._chunks[idx] for s, idx in scores[:k] if s > 0]
