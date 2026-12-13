"""Phase 2 tests for GitHub webhook HMAC verification, idempotency, and index status."""
from __future__ import annotations

import hashlib
import hmac
import json

import pytest


def _sign(secret: str, body: bytes) -> str:
    return "sha256=" + hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()


@pytest.mark.asyncio
async def test_webhook_rejects_bad_signature(test_client, monkeypatch):
    from backend.server.devagent import config

    monkeypatch.setenv("GITHUB_WEBHOOK_SECRET", "top-secret")
    config.get_settings.cache_clear()

    payload = json.dumps({"ref": "refs/heads/main"}).encode("utf-8")
    resp = await test_client.post(
        "/webhooks/github",
        content=payload,
        headers={
            "X-Hub-Signature-256": "sha256=deadbeef",
            "X-GitHub-Delivery": "deliv-1",
            "X-GitHub-Event": "push",
        },
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_webhook_accepts_valid_push_and_ignores_replay(test_client, monkeypatch):
    from backend.server.devagent import config
    from backend.server.devagent.routes import webhooks

    webhooks._PROCESSED_DELIVERIES.clear()
    monkeypatch.setenv("GITHUB_WEBHOOK_SECRET", "top-secret")
    config.get_settings.cache_clear()

    payload = json.dumps(
        {
            "ref": "refs/heads/main",
            "after": "abcdef1234567890",
            "repository": {"full_name": "alice/demo"},
            "commits": [{"added": ["a.py"], "modified": ["b.py"], "removed": ["c.py"]}],
        }
    ).encode("utf-8")
    headers = {
        "X-Hub-Signature-256": _sign("top-secret", payload),
        "X-GitHub-Delivery": "deliv-unique-1",
        "X-GitHub-Event": "push",
    }

    resp1 = await test_client.post("/webhooks/github", content=payload, headers=headers)
    assert resp1.status_code == 202
    assert resp1.json()["status"] == "accepted"

    # Replay with same X-GitHub-Delivery
    resp2 = await test_client.post("/webhooks/github", content=payload, headers=headers)
    assert resp2.status_code == 202
    assert resp2.json()["status"] == "ignored"
    assert resp2.json()["reason"] == "duplicate_delivery"


@pytest.mark.asyncio
async def test_index_status_endpoint(test_client):
    resp = await test_client.get("/api/repo/index-status?owner=alice&repo=demo")
    assert resp.status_code == 200
    assert resp.json()["status"] in ("pending", "indexing", "ready")
