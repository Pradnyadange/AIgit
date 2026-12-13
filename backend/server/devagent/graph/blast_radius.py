"""Blast radius, cycle detection, and version drift analysis."""
from __future__ import annotations

from collections import defaultdict, deque

from .dependency import RepoNode, build_dependency_edges


def compute_blast_radius(repos: list[RepoNode], changed_repo: str) -> list[str]:
    """Return all downstream repos that depend (directly or transitively) on *changed_repo*."""
    edges = build_dependency_edges(repos)
    # Reverse adjacency: provider -> list of consumers
    reverse_adj: dict[str, list[str]] = defaultdict(list)
    for consumer, provider in edges:
        reverse_adj[provider].append(consumer)

    visited: set[str] = set()
    queue: deque[str] = deque([changed_repo])
    impacted: list[str] = []
    while queue:
        cur = queue.popleft()
        for consumer in reverse_adj.get(cur, []):
            if consumer not in visited and consumer != changed_repo:
                visited.add(consumer)
                impacted.append(consumer)
                queue.append(consumer)
    return impacted


def detect_cycles(repos: list[RepoNode]) -> list[list[str]]:
    """Return any dependency cycles found among *repos*."""
    edges = build_dependency_edges(repos)
    adj: dict[str, list[str]] = defaultdict(list)
    for src, dst in edges:
        adj[src].append(dst)

    state: dict[str, int] = {}  # 0=unvisited, 1=visiting, 2=done
    cycles: list[list[str]] = []

    def dfs(node: str, path: list[str]) -> None:
        state[node] = 1
        for nxt in adj.get(node, []):
            if state.get(nxt, 0) == 1:
                idx = path.index(nxt)
                cycles.append(path[idx:] + [nxt])
            elif state.get(nxt, 0) == 0:
                dfs(nxt, path + [nxt])
        state[node] = 2

    for r in repos:
        if state.get(r.name, 0) == 0:
            dfs(r.name, [r.name])
    return cycles


def detect_version_drift(repos: list[RepoNode]) -> dict[str, dict[str, list[str]]]:
    """Return packages that have differing version specs across *repos*."""
    pkg_versions: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    for r in repos:
        for pkg, ver in r.dependencies.items():
            pkg_versions[pkg][ver].append(r.name)
    return {
        pkg: dict(vers)
        for pkg, vers in pkg_versions.items()
        if len(vers) > 1
    }
