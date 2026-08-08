"""Source file discovery with ignore rules."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from app.review_engine.limits import (
    DEFAULT_IGNORE_DIRS,
    DEFAULT_IGNORE_EXTENSIONS,
    ReviewLimits,
    get_review_limits,
)


@dataclass(frozen=True)
class DiscoveredFile:
    path: Path
    relative_path: str
    size: int


def discover_files(
    source_root: Path,
    *,
    limits: ReviewLimits | None = None,
    ignore_dirs: frozenset[str] | None = None,
    ignore_extensions: frozenset[str] | None = None,
) -> list[DiscoveredFile]:
    limits = limits or get_review_limits()
    ignore_dirs = ignore_dirs or DEFAULT_IGNORE_DIRS
    ignore_extensions = ignore_extensions or DEFAULT_IGNORE_EXTENSIONS

    discovered: list[DiscoveredFile] = []
    total_size = 0
    for path in sorted(source_root.rglob("*")):
        if not path.is_file():
            continue
        rel_parts = path.relative_to(source_root).parts
        if any(part in ignore_dirs for part in rel_parts):
            continue
        suffix = path.suffix.lower()
        name = path.name.lower()
        if suffix in ignore_extensions or name.endswith(".min.js") or name.endswith(".min.css"):
            continue
        if name in {"package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock"}:
            continue
        try:
            size = path.stat().st_size
        except OSError:
            continue
        if size > limits.max_review_file_size:
            continue
        if size == 0:
            continue
        total_size += size
        if total_size > limits.max_total_source_size:
            break
        discovered.append(
            DiscoveredFile(
                path=path,
                relative_path=str(path.relative_to(source_root)).replace("\\", "/"),
                size=size,
            )
        )
        if len(discovered) >= limits.max_review_files:
            break
    return discovered
