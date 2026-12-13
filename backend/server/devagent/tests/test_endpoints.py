"""Baseline endpoint tests for DevAgent app.py."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest


def _make_github_user_response(login: str = "testuser") -> MagicMock:
    mock = MagicMock()
    mock.status_code = 200
    mock.json.return_value = {
        "login": login,
        "name": "Test User",
        "avatar_url": "https://example.com/avatar.png",
        "email": "test@example.com",
    }
    return mock


def _fail_response(status: int = 401) -> MagicMock:
    mock = MagicMock()
    mock.status_code = status
    mock.json.return_value = {}
    return mock


@pytest.mark.asyncio
async def test_root_returns_200(test_client):
    resp = await test_client.get("/")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_dashboard_redirects_when_not_logged_in(test_client):
    resp = await test_client.get("/dashboard", follow_redirects=False)
    assert resp.status_code == 303
    assert resp.headers["location"] == "/"


@pytest.mark.asyncio
async def test_api_repos_requires_auth(test_client):
    resp = await test_client.get("/api/repos")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_api_efficiency_requires_auth(test_client):
    resp = await test_client.get("/api/repo/efficiency?owner=x&repo=y")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_api_agent_query_requires_auth(test_client):
    resp = await test_client.post(
        "/api/agent/query",
        json={"owner": "x", "repo": "y", "query": "login"},
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_login_invalid_pat(test_client):
    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = _fail_response(401)
        resp = await test_client.post(
            "/login", data={"token": "ghp_invalid"}, follow_redirects=False
        )
    assert resp.status_code == 200
    assert b"Invalid" in resp.content


@pytest.mark.asyncio
async def test_login_success_sets_opaque_sid(test_client):
    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = _make_github_user_response()
        resp = await test_client.post(
            "/login", data={"token": "ghp_validtoken"}, follow_redirects=False
        )
    assert resp.status_code == 303
    assert resp.headers["location"] == "/dashboard"
    assert "ghp_validtoken" not in str(resp.cookies)


@pytest.mark.asyncio
async def test_logout_clears_session(test_client):
    resp = await test_client.post("/logout", follow_redirects=False)
    assert resp.status_code == 303
    assert resp.headers["location"] == "/"
