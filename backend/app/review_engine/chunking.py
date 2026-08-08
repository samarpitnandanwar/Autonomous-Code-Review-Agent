"""Code chunking for AI context."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from app.review_engine.discovery import DiscoveredFile
from app.review_engine.languages import detect_language
from app.review_engine.limits import ReviewLimits, get_review_limits


@dataclass(frozen=True)
class CodeChunk:
    file_path: str
    language: str
    start_line: int
    end_line: int
    content: str


def _split_lines(text: str) -> list[str]:
    return text.splitlines()


def chunk_file(
    file: DiscoveredFile,
    *,
    max_lines: int = 120,
) -> list[CodeChunk]:
    language = detect_language(file.relative_path) or "Unknown"
    try:
        text = file.path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return []
    lines = _split_lines(text)
    if not lines:
        return []

    chunks: list[CodeChunk] = []
    start = 0
    while start < len(lines):
        end = min(start + max_lines, len(lines))
        # Prefer splitting on blank lines / def / class boundaries near the end.
        if end < len(lines):
            window = range(end - 1, start + max(20, max_lines // 2), -1)
            for idx in window:
                stripped = lines[idx].strip()
                if stripped == "" or stripped.startswith(("def ", "class ", "function ", "export ")):
                    end = idx + (0 if stripped == "" else 0)
                    if stripped:
                        end = idx
                    if end > start:
                        break
        content = "\n".join(lines[start:end])
        chunks.append(
            CodeChunk(
                file_path=file.relative_path,
                language=language,
                start_line=start + 1,
                end_line=end,
                content=content,
            )
        )
        start = end
    return chunks


def build_ai_chunks(
    files: list[DiscoveredFile],
    *,
    limits: ReviewLimits | None = None,
    preferred_paths: set[str] | None = None,
) -> list[CodeChunk]:
    limits = limits or get_review_limits()
    preferred_paths = preferred_paths or set()

    ranked = sorted(
        files,
        key=lambda item: (
            0 if item.relative_path in preferred_paths else 1,
            0 if detect_language(item.relative_path) in {"Python", "TypeScript", "JavaScript", "C#", "Java"} else 1,
            item.size,
        ),
    )

    selected: list[CodeChunk] = []
    total_chars = 0
    for item in ranked:
        for chunk in chunk_file(item):
            size = len(chunk.content)
            if total_chars + size > limits.max_ai_context_size:
                return selected
            selected.append(chunk)
            total_chars += size
            if len(selected) >= limits.max_ai_chunks:
                return selected
    return selected
