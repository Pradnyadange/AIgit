"""Phase 3a unit tests for AST-aware chunking and language detection."""
from __future__ import annotations

from backend.server.devagent.rag.chunker import chunk_file
from backend.server.devagent.rag.languages import detect_language


def test_detect_language():
    assert detect_language("src/main.py") == "python"
    assert detect_language("app/index.tsx") == "typescript"
    assert detect_language("notes.txt") == "text"


def test_chunk_python_ast_extracts_symbols_and_lines():
    code = (
        "def alpha():\n"
        "    return 1\n\n"
        "class Beta:\n"
        "    def method(self):\n"
        "        return 2\n"
    )
    chunks = chunk_file("alice/demo", "src/mod.py", code, commit_sha="abc1234")
    symbols = {c.symbol for c in chunks}
    assert "alpha" in symbols
    assert "Beta" in symbols
    assert "method" in symbols
    alpha = next(c for c in chunks if c.symbol == "alpha")
    assert alpha.start_line == 1
    assert alpha.end_line == 2
    assert alpha.language == "python"
    assert alpha.commit_sha == "abc1234"
    assert len(alpha.content_hash) == 16


def test_chunk_text_fallback():
    text = "\n".join(f"line {i}" for i in range(1, 51))
    chunks = chunk_file("alice/demo", "README.txt", text, window_lines=25, overlap_lines=5)
    assert len(chunks) >= 2
    assert chunks[0].language == "text"
    assert chunks[0].start_line == 1
