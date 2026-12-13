"""Multi-repo dependency graph & blast-radius routes."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from ..graph.blast_radius import compute_blast_radius, detect_cycles, detect_version_drift
from ..graph.dependency import RepoNode, build_dependency_edges

router = APIRouter(tags=["graph"])


@router.get("/api/graph/dependency")
async def get_dependency_graph() -> dict[str, Any]:
    """Return sample/workspace dependency graph edges."""
    sample = [
        RepoNode("core-auth", {"fastapi": "==0.141.1"}),
        RepoNode("api-gateway", {"core-auth": "^1.0", "fastapi": "==0.141.1"}),
        RepoNode("web-ui", {"api-gateway": "^1.0"}),
    ]
    edges = build_dependency_edges(sample)
    return {
        "nodes": [r.name for r in sample],
        "edges": [{"source": s, "target": t} for s, t in edges],
        "cycles": detect_cycles(sample),
        "version_drift": detect_version_drift(sample),
    }


@router.get("/api/graph/blast-radius")
async def get_blast_radius(changed: str = "core-auth") -> dict[str, Any]:
    """Return downstream impacted repos for *changed*."""
    sample = [
        RepoNode("core-auth", {"fastapi": "==0.141.1"}),
        RepoNode("api-gateway", {"core-auth": "^1.0", "fastapi": "==0.141.1"}),
        RepoNode("web-ui", {"api-gateway": "^1.0"}),
    ]
    return {
        "changed": changed,
        "impacted": compute_blast_radius(sample, changed),
    }


@router.get("/graph", response_class=HTMLResponse)
async def graph_page(request: Request) -> HTMLResponse:
    from ...app import templates

    return templates.TemplateResponse(request, "graph.html", {"request": request})
