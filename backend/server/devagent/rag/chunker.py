"""AST-aware code chunker with metadata and content hashing."""
from __future__ import annotations

import ast
import hashlib
from dataclasses import dataclass

from .languages import detect_language


@dataclass(slots=True)
class CodeChunk:
    repo: str
    path: str
    language: str
    symbol: str
    start_line: int
    end_line: int
    commit_sha: str
    content_hash: str
    text: str


def _hash_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def _chunk_python_ast(
    repo: str, path: str, source: str, commit_sha: str
) -> list[CodeChunk]:
    lines = source.splitlines()
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []

    chunks: list[CodeChunk] = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            start = getattr(node, "lineno", 1)
            end = getattr(node, "end_lineno", start) or start
            snippet = "\n".join(lines[start - 1 : end])
            if snippet.strip():
                chunks.append(
                    CodeChunk(
                        repo=repo,
                        path=path,
                        language="python",
                        symbol=node.name,
                        start_line=start,
                        end_line=end,
                        commit_sha=commit_sha,
                        content_hash=_hash_text(snippet),
                        text=snippet,
                    )
                )
    return chunks


def chunk_file(
    repo: str,
    path: str,
    source: str,
    commit_sha: str = "HEAD",
    *,
    window_lines: int = 40,
    overlap_lines: int = 8,
) -> list[CodeChunk]:
    """Chunk *source* into AST-aware (or line-window fallback) CodeChunks."""
    if not source.strip():
        return []

    lang = detect_language(path)
    if lang == "python":
        ast_chunks = _chunk_python_ast(repo, path, source, commit_sha)
        if ast_chunks:
            return ast_chunks

    lines = source.splitlines()
    chunks: list[CodeChunk] = []
    step = max(1, window_lines - overlap_lines)
    for idx in range(0, len(lines), step):
        end_idx = min(len(lines), idx + window_lines)
        snippet = "\n".join(lines[idx:end_idx])
        if snippet.strip():
            chunks.append(
                CodeChunk(
                    repo=repo,
                    path=path,
                    language=lang,
                    symbol=f"lines_{idx + 1}_{end_idx}",
                    start_line=idx + 1,
                    end_line=end_idx,
                    commit_sha=commit_sha,
                    content_hash=_hash_text(snippet),
                    text=snippet,
                )
            )
        if end_idx >= len(lines):
            break
    return chunks
