"""Pydantic v2 request and response schemas for DevAgent endpoints.

All `await request.json()` calls in app.py are replaced with these typed
models.  The `Body(...)` annotation is used in endpoint signatures.
"""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Shared / common
# ---------------------------------------------------------------------------


class RepoBody(BaseModel):
    """Minimum payload identifying a repository."""

    owner: str = Field(..., min_length=1)
    repo: str = Field(..., min_length=1)


# ---------------------------------------------------------------------------
# /api/agent/query
# ---------------------------------------------------------------------------


class AgentQueryBody(BaseModel):
    owner: str = Field(..., min_length=1)
    repo: str = Field(..., min_length=1)
    query: str = Field(..., min_length=1)
    commit_sha: str = Field(default="HEAD")


class AgentQueryResponse(BaseModel):
    answer: str


# ---------------------------------------------------------------------------
# /api/repo/semantic-memory
# ---------------------------------------------------------------------------


class SemanticMemoryBody(BaseModel):
    owner: str = Field(..., min_length=1)
    repo: str = Field(..., min_length=1)
    query: str = Field(default="")
    commit_sha: str = Field(default="HEAD")


class SemanticMemoryResponse(BaseModel):
    analysis: str
    metadata: dict[str, Any] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# /api/repo/commit-comparison
# ---------------------------------------------------------------------------


class CommitComparisonBody(BaseModel):
    owner: str = Field(..., min_length=1)
    repo: str = Field(..., min_length=1)
    query: str = Field(default="")  # "base_sha,target_sha" or empty


class CommitComparisonResponse(BaseModel):
    analysis: str


# ---------------------------------------------------------------------------
# /api/repo/change-risk-radar  (and other simple repo analysis endpoints)
# ---------------------------------------------------------------------------


class AnalysisResponse(BaseModel):
    analysis: str


# ---------------------------------------------------------------------------
# /api/memory/preferences
# ---------------------------------------------------------------------------


class PreferencesBody(BaseModel):
    preferences: dict[str, Any] = Field(default_factory=dict)


class PreferencesResponse(BaseModel):
    preferences: dict[str, Any] = Field(default_factory=dict)
    username: str = Field(default="")
