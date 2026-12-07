"""Async repository layer for DevAgent.

Each function maps to exactly one database concern.  All raw
`sqlite3`/`closing()` calls from `app.py` are replaced by these functions.

Usage::

    from backend.server.devagent.db.repository import get_efficiency_metrics

    metrics = await get_efficiency_metrics("owner/repo")
"""
from __future__ import annotations

import json
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from .engine import get_session
from .models import (
    AnalysisCache,
    DeveloperPreference,
    EfficiencyMetric,
    EvidenceStore,
    FileChunk,
    Snapshot,
)


# ---------------------------------------------------------------------------
# developer_preferences
# ---------------------------------------------------------------------------


async def get_preferences(username: str) -> dict[str, Any] | None:
    """Return parsed preference dict for *username*, or None if not found."""
    async with get_session() as session:
        row = await session.scalar(
            select(DeveloperPreference).where(
                DeveloperPreference.username == username
            )
        )
    if row is None or row.preferences is None:
        return None
    try:
        return json.loads(row.preferences)  # type: ignore[return-value]
    except (json.JSONDecodeError, TypeError):
        return {}


async def upsert_preferences(username: str, preferences: dict[str, Any]) -> None:
    """Insert or update preferences for *username*."""
    pref_json = json.dumps(preferences)
    async with get_session() as session:
        existing = await session.scalar(
            select(DeveloperPreference).where(
                DeveloperPreference.username == username
            )
        )
        if existing is None:
            session.add(DeveloperPreference(username=username, preferences=pref_json))
        else:
            existing.preferences = pref_json


# ---------------------------------------------------------------------------
# efficiency_metrics
# ---------------------------------------------------------------------------


async def get_efficiency_metrics(repository: str) -> dict[str, Any] | None:
    """Return efficiency metrics for *repository*, or None if not recorded."""
    async with get_session() as session:
        row = await session.scalar(
            select(EfficiencyMetric).where(
                EfficiencyMetric.repository == repository
            )
        )
    if row is None:
        return None
    return {
        "cache_hits": row.cache_hits or 0,
        "chunks_reused": row.chunks_reused or 0,
        "files_reprocessed": row.files_reprocessed or 0,
        "indexing_duration_ms": row.indexing_duration_ms or 0.0,
        "storage_saved_kb": row.storage_saved_kb or 0.0,
    }


async def upsert_efficiency_metrics(
    repository: str,
    *,
    cache_hits: int = 0,
    chunks_reused: int = 0,
    files_reprocessed: int = 0,
    indexing_duration_ms: float = 0.0,
    storage_saved_kb: float = 0.0,
) -> None:
    """Insert or update efficiency metrics for *repository*."""
    async with get_session() as session:
        existing = await session.scalar(
            select(EfficiencyMetric).where(
                EfficiencyMetric.repository == repository
            )
        )
        if existing is None:
            session.add(
                EfficiencyMetric(
                    repository=repository,
                    cache_hits=cache_hits,
                    chunks_reused=chunks_reused,
                    files_reprocessed=files_reprocessed,
                    indexing_duration_ms=indexing_duration_ms,
                    storage_saved_kb=storage_saved_kb,
                )
            )
        else:
            existing.cache_hits = cache_hits
            existing.chunks_reused = chunks_reused
            existing.files_reprocessed = files_reprocessed
            existing.indexing_duration_ms = indexing_duration_ms
            existing.storage_saved_kb = storage_saved_kb


# ---------------------------------------------------------------------------
# analysis_cache
# ---------------------------------------------------------------------------


async def get_analysis_cache(
    repository: str, commit_sha: str, feature: str
) -> str | None:
    """Return cached result text, or None if cache miss."""
    async with get_session() as session:
        row = await session.scalar(
            select(AnalysisCache).where(
                AnalysisCache.repository == repository,
                AnalysisCache.commit_sha == commit_sha,
                AnalysisCache.feature == feature,
            )
        )
    return row.result_text if row else None


async def upsert_analysis_cache(
    repository: str, commit_sha: str, feature: str, result_text: str
) -> None:
    """Insert or update an analysis cache entry."""
    async with get_session() as session:
        existing = await session.scalar(
            select(AnalysisCache).where(
                AnalysisCache.repository == repository,
                AnalysisCache.commit_sha == commit_sha,
                AnalysisCache.feature == feature,
            )
        )
        if existing is None:
            session.add(
                AnalysisCache(
                    repository=repository,
                    commit_sha=commit_sha,
                    feature=feature,
                    result_text=result_text,
                )
            )
        else:
            existing.result_text = result_text


# ---------------------------------------------------------------------------
# evidence_store
# ---------------------------------------------------------------------------


async def store_evidence(
    *,
    repository: str,
    commit_sha: str,
    file_path: str,
    start_line: int,
    end_line: int,
    category: str,
    snippet: str,
    provenance: str,
) -> None:
    """Append an evidence record to the store."""
    async with get_session() as session:
        session.add(
            EvidenceStore(
                repository=repository,
                commit_sha=commit_sha,
                file_path=file_path,
                start_line=start_line,
                end_line=end_line,
                category=category,
                snippet=snippet,
                provenance=provenance,
            )
        )


# ---------------------------------------------------------------------------
# snapshots
# ---------------------------------------------------------------------------


async def record_snapshot(
    repository: str, commit_sha: str, parent_sha: str | None
) -> None:
    """Record a repository snapshot."""
    async with get_session() as session:
        session.add(
            Snapshot(
                repository=repository,
                commit_sha=commit_sha,
                parent_sha=parent_sha,
            )
        )


# ---------------------------------------------------------------------------
# file_chunks
# ---------------------------------------------------------------------------


async def upsert_file_chunk(
    content_hash: str,
    language: str,
    symbol_name: str,
    content: str,
) -> None:
    """Insert a file chunk if its content hash is new (idempotent)."""
    async with get_session() as session:
        existing = await session.scalar(
            select(FileChunk).where(FileChunk.content_hash == content_hash)
        )
        if existing is None:
            session.add(
                FileChunk(
                    content_hash=content_hash,
                    language=language,
                    symbol_name=symbol_name,
                    content=content,
                )
            )
