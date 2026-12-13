"""Language detection registry for DevAgent RAG."""
from __future__ import annotations

from pathlib import Path

EXT_TO_LANG: dict[str, str] = {
    ".py": "python",
    ".js": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".go": "go",
    ".rs": "rust",
    ".java": "java",
    ".cpp": "cpp",
    ".c": "c",
    ".h": "c",
    ".md": "markdown",
}


def detect_language(file_path: str) -> str:
    """Return normalized language name for a file path."""
    ext = Path(file_path).suffix.lower()
    return EXT_TO_LANG.get(ext, "text")
