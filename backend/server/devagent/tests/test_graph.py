"""Phase 4 tests for multi-repo dependency graph, blast radius, cycles, and version drift."""
from __future__ import annotations

import pytest

from backend.server.devagent.graph.blast_radius import (
    compute_blast_radius,
    detect_cycles,
    detect_version_drift,
)
from backend.server.devagent.graph.dependency import RepoNode, parse_requirements_txt


def test_parse_requirements_txt():
    deps = parse_requirements_txt("fastapi==0.141.1\n# comment\nuvicorn>=0.24.0\n")
    assert deps["fastapi"] == "==0.141.1"
    assert deps["uvicorn"] == ">=0.24.0"


def test_3_repo_blast_radius_and_drift():
    repos = [
        RepoNode("core-auth", {"fastapi": "==0.141.1"}),
        RepoNode("api-gateway", {"core-auth": "^1.0", "fastapi": "==0.140.0"}),
        RepoNode("web-ui", {"api-gateway": "^1.0"}),
    ]
    impacted = compute_blast_radius(repos, "core-auth")
    assert impacted == ["api-gateway", "web-ui"]
    drift = detect_version_drift(repos)
    assert "fastapi" in drift


def test_cycle_detection():
    repos = [
        RepoNode("a", {"b": "*"}),
        RepoNode("b", {"a": "*"}),
    ]
    cycles = detect_cycles(repos)
    assert len(cycles) >= 1


@pytest.mark.asyncio
async def test_graph_endpoints(test_client):
    r1 = await test_client.get("/api/graph/dependency")
    assert r1.status_code == 200
    assert len(r1.json()["edges"]) == 2

    r2 = await test_client.get("/api/graph/blast-radius?changed=core-auth")
    assert r2.status_code == 200
    assert r2.json()["impacted"] == ["api-gateway", "web-ui"]
