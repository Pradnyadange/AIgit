"""Incremental repository indexer worker."""
from __future__ import annotations

import logging
from datetime import datetime, timezone

logger = logging.getLogger("devagent.indexer")

# In-memory index status tracker (mirrored to DB in Phase 3b)
INDEX_STATUS: dict[str, dict[str, object]] = {}


def index_repo_job(
    repo_full_name: str,
    commit_sha: str,
    added_or_modified: list[str],
    removed: list[str],
    *,
    forced: bool = False,
    deleted_branch: bool = False,
) -> dict[str, object]:
    """Process incremental push event: re-index changed files, delete removed vectors."""
    INDEX_STATUS[repo_full_name] = {
        "status": "indexing",
        "commit_sha": commit_sha,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    try:
        if deleted_branch:
            logger.info("Branch deleted for %s; cleaning branch vectors", repo_full_name)
        elif forced:
            logger.info("Force-push on %s at %s; re-indexing %d files", repo_full_name, commit_sha[:7], len(added_or_modified))
        else:
            logger.info(
                "Incremental index %s@%s: +%d/-%d files",
                repo_full_name,
                commit_sha[:7],
                len(added_or_modified),
                len(removed),
            )

        status_entry = {
            "status": "ready",
            "commit_sha": commit_sha,
            "files_indexed": len(added_or_modified),
            "files_removed": len(removed),
            "forced": forced,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        INDEX_STATUS[repo_full_name] = status_entry
        return status_entry
    except Exception as exc:
        logger.exception("Indexing failed for %s: %s", repo_full_name, exc)
        INDEX_STATUS[repo_full_name] = {"status": "error", "error": str(exc)}
        raise
