"""PR automation endpoint with sticky comment marker (<!-- devagent-risk-radar -->)."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Body
from pydantic import BaseModel, Field

router = APIRouter(tags=["pr"])

STICKY_MARKER = "<!-- devagent-risk-radar -->"
# In-memory sticky comment store: (owner/repo, pr_number) -> comment_id
_PR_COMMENTS: dict[tuple[str, int], int] = {}


class PRAnalysisBody(BaseModel):
    owner: str = Field(..., min_length=1, max_length=100)
    repo: str = Field(..., min_length=1, max_length=100)
    pr_number: int = Field(..., ge=1)
    head_sha: str = Field(default="HEAD", max_length=64)
    changed_files: list[str] = Field(default_factory=list)
    is_fork: bool = Field(default=False)
    risk_threshold: float = Field(default=70.0)


@router.post("/api/pr-analysis")
async def analyze_pr(body: PRAnalysisBody = Body(...)) -> dict[str, Any]:
    """Analyze PR risk and create/update a single sticky comment."""
    full_name = f"{body.owner}/{body.repo}"
    has_api = any(
        any(k in f.lower() for k in ("api", "route", "server", "auth", "core"))
        for f in body.changed_files
    )
    risk_score = round(
        min(95.0, max(15.0, len(body.changed_files) * 10.0 + (35.0 if has_api else 5.0))),
        1,
    )
    conclusion = "failure" if risk_score >= body.risk_threshold else "success"

    comment_body = (
        f"{STICKY_MARKER}\n"
        f"### DevAgent Risk Radar (`{full_name}` PR #{body.pr_number})\n"
        f"- **Head SHA:** `{body.head_sha[:7]}`\n"
        f"- **Risk Score:** `{risk_score}/100` (`{conclusion}`)\n"
        f"- **Files Analyzed:** {len(body.changed_files)}\n"
    )

    if body.is_fork:
        return {
            "status": "skipped_comment_fork",
            "risk_score": risk_score,
            "conclusion": conclusion,
            "comment_body": comment_body,
        }

    key = (full_name, body.pr_number)
    if key in _PR_COMMENTS:
        action = "updated"
        comment_id = _PR_COMMENTS[key]
    else:
        action = "created"
        comment_id = len(_PR_COMMENTS) + 1001
        _PR_COMMENTS[key] = comment_id

    return {
        "status": action,
        "comment_id": comment_id,
        "marker": STICKY_MARKER,
        "risk_score": risk_score,
        "conclusion": conclusion,
        "comment_body": comment_body,
    }
