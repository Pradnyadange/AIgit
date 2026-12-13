"""GitHub webhook receiver with HMAC-SHA256 verification and idempotency."""
from __future__ import annotations

import hashlib
import hmac
from typing import Any

from fastapi import APIRouter, BackgroundTasks, Header, HTTPException, Request

from ..config import get_settings
from ..workers.indexer import INDEX_STATUS, index_repo_job
from ..workers.queue import dispatcher

router = APIRouter(tags=["webhooks"])

# Idempotency store for X-GitHub-Delivery (backed by Redis/Postgres in prod)
_PROCESSED_DELIVERIES: set[str] = set()


def _verify_signature(secret: str, payload: bytes, signature_header: str | None) -> bool:
    if not secret or not signature_header or not signature_header.startswith("sha256="):
        return False
    expected = "sha256=" + hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature_header)


@router.post("/webhooks/github", status_code=202)
async def github_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    x_hub_signature_256: str | None = Header(default=None),
    x_github_delivery: str | None = Header(default=None),
    x_github_event: str = Header(default="push"),
) -> dict[str, Any]:
    """Verify HMAC-SHA256 signature, enforce idempotency, reply 202 fast."""
    settings = get_settings()
    body = await request.body()

    if not _verify_signature(settings.GITHUB_WEBHOOK_SECRET, body, x_hub_signature_256):
        raise HTTPException(status_code=401, detail="Invalid webhook signature")

    if x_github_delivery and x_github_delivery in _PROCESSED_DELIVERIES:
        return {"status": "ignored", "reason": "duplicate_delivery", "delivery_id": x_github_delivery}

    if x_github_delivery:
        _PROCESSED_DELIVERIES.add(x_github_delivery)

    payload = await request.json()
    if x_github_event == "push":
        repo_name = payload.get("repository", {}).get("full_name", "")
        commit_sha = payload.get("after", "")
        deleted_branch = bool(payload.get("deleted", False))
        forced = bool(payload.get("forced", False))
        added_or_modified: list[str] = []
        removed: list[str] = []
        for c in payload.get("commits", []):
            added_or_modified.extend(c.get("added", []))
            added_or_modified.extend(c.get("modified", []))
            removed.extend(c.get("removed", []))

        job_id = dispatcher.enqueue(
            index_repo_job,
            repo_name,
            commit_sha,
            list(dict.fromkeys(added_or_modified)),
            list(dict.fromkeys(removed)),
            forced=forced,
            deleted_branch=deleted_branch,
            background_tasks=background_tasks,
        )
        return {"status": "accepted", "job_id": job_id, "delivery_id": x_github_delivery}

    return {"status": "accepted", "event": x_github_event, "delivery_id": x_github_delivery}


@router.get("/api/repo/index-status")
async def get_index_status(owner: str, repo: str) -> dict[str, Any]:
    """Return live index status for a repository."""
    full_name = f"{owner}/{repo}"
    return dict(INDEX_STATUS.get(full_name, {"status": "pending", "repository": full_name}))
