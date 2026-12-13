"""Manifest parser and cross-repo dependency graph builder."""
from __future__ import annotations

import json
import re
import tomllib
from dataclasses import dataclass, field


@dataclass(slots=True)
class RepoNode:
    name: str
    dependencies: dict[str, str] = field(default_factory=dict)  # pkg -> version_spec


def parse_package_json(content: str) -> dict[str, str]:
    data = json.loads(content)
    deps: dict[str, str] = {}
    deps.update(data.get("dependencies", {}))
    deps.update(data.get("devDependencies", {}))
    return {str(k): str(v) for k, v in deps.items()}


def parse_requirements_txt(content: str) -> dict[str, str]:
    deps: dict[str, str] = {}
    for raw in content.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        m = re.match(r"^([A-Za-z0-9_.\-]+)\s*(.*)$", line)
        if m:
            deps[m.group(1).lower()] = m.group(2).strip() or "*"
    return deps


def parse_pyproject_toml(content: str) -> dict[str, str]:
    data = tomllib.loads(content)
    deps: dict[str, str] = {}
    for item in data.get("project", {}).get("dependencies", []):
        m = re.match(r"^([A-Za-z0-9_.\-]+)\s*(.*)$", str(item).strip())
        if m:
            deps[m.group(1).lower()] = m.group(2).strip() or "*"
    return deps


def build_dependency_edges(repos: list[RepoNode]) -> list[tuple[str, str]]:
    """Return directed edges (consumer -> provider) where *consumer* depends on *provider*."""
    repo_names = {r.name.lower(): r.name for r in repos}
    edges: list[tuple[str, str]] = []
    for r in repos:
        for dep_name in r.dependencies:
            target = repo_names.get(dep_name.lower())
            if target and target != r.name:
                edges.append((r.name, target))
    return edges
