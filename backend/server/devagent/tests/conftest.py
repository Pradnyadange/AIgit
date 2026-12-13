"""Pytest fixtures shared across all DevAgent tests."""
from __future__ import annotations

import pytest_asyncio
from httpx import ASGITransport, AsyncClient


@pytest_asyncio.fixture(scope="function")
async def test_client():
    """AsyncClient against the DevAgent FastAPI app."""
    from backend.server.app import app

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
