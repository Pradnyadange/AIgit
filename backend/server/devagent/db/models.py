"""SQLAlchemy 2 ORM models for DevAgent.

These models mirror the existing 6 SQLite tables created by the legacy
`init_db()` function in `app.py`.  Column names and types are preserved
exactly so that the existing SQLite database can be used without schema
changes.

When migrating to PostgreSQL the Alembic migration adds the new tables
(users, workspaces, repos, etc.) while these 6 tables are carried forward.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Float, Integer, Text, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class DeveloperPreference(Base):
    """Stores per-user JSON preference blobs."""

    __tablename__ = "developer_preferences"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str | None] = mapped_column(Text, unique=True, index=True)
    preferences: Mapped[str | None] = mapped_column(Text)  # JSON string


class Snapshot(Base):
    """Records repository snapshots (commit → parent mapping)."""

    __tablename__ = "snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    repository: Mapped[str | None] = mapped_column(Text, index=True)
    commit_sha: Mapped[str | None] = mapped_column(Text)
    parent_sha: Mapped[str | None] = mapped_column(Text)
    timestamp: Mapped[datetime | None] = mapped_column(
        DateTime, server_default=func.now()
    )


class FileChunk(Base):
    """Stores deduplicated code chunks by content hash."""

    __tablename__ = "file_chunks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    content_hash: Mapped[str | None] = mapped_column(Text, unique=True, index=True)
    language: Mapped[str | None] = mapped_column(Text)
    symbol_name: Mapped[str | None] = mapped_column(Text)
    content: Mapped[str | None] = mapped_column(Text)


class AnalysisCache(Base):
    """Caches analysis results keyed by (repository, commit_sha, feature)."""

    __tablename__ = "analysis_cache"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    repository: Mapped[str | None] = mapped_column(Text, index=True)
    commit_sha: Mapped[str | None] = mapped_column(Text)
    feature: Mapped[str | None] = mapped_column(Text)
    result_text: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime | None] = mapped_column(
        DateTime, server_default=func.now()
    )


class EvidenceStore(Base):
    """Stores evidence snippets with provenance."""

    __tablename__ = "evidence_store"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    repository: Mapped[str | None] = mapped_column(Text, index=True)
    commit_sha: Mapped[str | None] = mapped_column(Text)
    file_path: Mapped[str | None] = mapped_column(Text)
    start_line: Mapped[int | None] = mapped_column(Integer)
    end_line: Mapped[int | None] = mapped_column(Integer)
    category: Mapped[str | None] = mapped_column(Text)
    snippet: Mapped[str | None] = mapped_column(Text)
    provenance: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime | None] = mapped_column(
        DateTime, server_default=func.now()
    )


class EfficiencyMetric(Base):
    """Tracks per-repository indexing efficiency metrics."""

    __tablename__ = "efficiency_metrics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    repository: Mapped[str | None] = mapped_column(Text, unique=True, index=True)
    cache_hits: Mapped[int | None] = mapped_column(Integer, default=0)
    chunks_reused: Mapped[int | None] = mapped_column(Integer, default=0)
    files_reprocessed: Mapped[int | None] = mapped_column(Integer, default=0)
    indexing_duration_ms: Mapped[float | None] = mapped_column(Float, default=0.0)
    storage_saved_kb: Mapped[float | None] = mapped_column(Float, default=0.0)
