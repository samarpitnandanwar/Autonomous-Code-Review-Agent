"""Review engine configuration limits."""

from __future__ import annotations

from dataclasses import dataclass, field

from app.core.config import get_settings


@dataclass(frozen=True)
class ReviewLimits:
    max_review_files: int = 400
    max_review_file_size: int = 256 * 1024
    max_total_source_size: int = 20 * 1024 * 1024
    max_ai_context_size: int = 80_000
    max_ai_chunks: int = 24
    review_timeout_seconds: int = 600
    max_extracted_bytes: int = 200 * 1024 * 1024
    max_extracted_files: int = 5_000


def get_review_limits() -> ReviewLimits:
    settings = get_settings()
    return ReviewLimits(
        max_review_files=settings.max_review_files,
        max_review_file_size=settings.max_review_file_size,
        max_total_source_size=settings.max_total_source_size,
        max_ai_context_size=settings.max_ai_context_size,
        max_ai_chunks=settings.max_ai_chunks,
        review_timeout_seconds=settings.review_timeout_seconds,
    )


DEFAULT_IGNORE_DIRS = frozenset(
    {
        ".git",
        "node_modules",
        ".venv",
        "venv",
        "__pycache__",
        "bin",
        "obj",
        "dist",
        "build",
        "coverage",
        ".next",
        "target",
        ".tox",
        ".mypy_cache",
        ".pytest_cache",
        ".idea",
        ".vscode",
    }
)

DEFAULT_IGNORE_EXTENSIONS = frozenset(
    {
        ".png",
        ".jpg",
        ".jpeg",
        ".gif",
        ".webp",
        ".ico",
        ".mp4",
        ".mov",
        ".avi",
        ".zip",
        ".tar",
        ".gz",
        ".7z",
        ".rar",
        ".exe",
        ".dll",
        ".so",
        ".dylib",
        ".pdf",
        ".woff",
        ".woff2",
        ".ttf",
        ".eot",
        ".map",
        ".lock",
        ".pyc",
        ".class",
        ".jar",
        ".war",
        ".min.js",
        ".min.css",
    }
)
