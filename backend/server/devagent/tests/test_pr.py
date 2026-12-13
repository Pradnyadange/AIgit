"""Phase 5 tests for PR automation, sticky comments, and fork safety."""
from __future__ import annotations

import pytest


@pytest.mark.asyncio
async def test_pr_analysis_creates_then_updates_sticky_comment(test_client):
    from backend.server.devagent.routes import pr

    pr._PR_COMMENTS.clear()

    payload = {
        "owner": "alice",
        "repo": "demo",
        "pr_number": 42,
        "head_sha": "abcdef1",
        "changed_files": ["backend/server/auth.py", "README.md"],
        "is_fork": False,
    }
    r1 = await test_client.post("/api/pr-analysis", json=payload)
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["status"] == "created"
    assert "<!-- devagent-risk-radar -->" in d1["comment_body"]

    # Second run on same PR updates the existing comment (no duplicate)
    r2 = await test_client.post("/api/pr-analysis", json=payload)
    assert r2.status_code == 200
    d2 = r2.json()
    assert d2["status"] == "updated"
    assert d2["comment_id"] == d1["comment_id"]


@pytest.mark.asyncio
async def test_pr_analysis_skips_comment_on_fork(test_client):
    payload = {
        "owner": "alice",
        "repo": "demo",
        "pr_number": 43,
        "head_sha": "1234567",
        "changed_files": ["README.md"],
        "is_fork": True,
    }
    resp = await test_client.post("/api/pr-analysis", json=payload)
    assert resp.status_code == 200
    assert resp.json()["status"] == "skipped_comment_fork"
