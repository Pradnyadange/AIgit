"""Phase 1 tests for Supabase PKCE GitHub OAuth routes."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest


@pytest.mark.asyncio
async def test_auth_github_requires_supabase_config(test_client, monkeypatch):
    from backend.server.devagent import config

    monkeypatch.setenv("SUPABASE_URL", "")
    config.get_settings.cache_clear()
    resp = await test_client.get("/auth/github", follow_redirects=False)
    assert resp.status_code == 503


@pytest.mark.asyncio
async def test_auth_github_redirects_with_pkce(test_client, monkeypatch):
    from backend.server.devagent import config

    monkeypatch.setenv("SUPABASE_URL", "https://example.supabase.co")
    config.get_settings.cache_clear()
    resp = await test_client.get("/auth/github", follow_redirects=False)
    assert resp.status_code == 302
    loc = resp.headers["location"]
    assert "https://example.supabase.co/auth/v1/authorize" in loc
    assert "code_challenge=" in loc
    assert "code_challenge_method=S256" in loc


@pytest.mark.asyncio
async def test_auth_callback_missing_code_redirects_with_error(test_client):
    resp = await test_client.get("/auth/callback?error=access_denied", follow_redirects=False)
    assert resp.status_code == 303
    assert "error=" in resp.headers["location"]


@pytest.mark.asyncio
async def test_auth_disconnect_github(test_client):
    resp = await test_client.post("/auth/disconnect-github")
    assert resp.status_code == 200
    assert resp.json()["status"] == "disconnected"
