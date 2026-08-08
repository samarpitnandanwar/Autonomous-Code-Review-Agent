"""Language detection from file extensions."""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass

from app.review_engine.discovery import DiscoveredFile

EXTENSION_LANGUAGE = {
    ".py": "Python",
    ".cs": "C#",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".mjs": "JavaScript",
    ".cjs": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".java": "Java",
    ".go": "Go",
    ".rs": "Rust",
    ".cpp": "C++",
    ".cc": "C++",
    ".cxx": "C++",
    ".hpp": "C++",
    ".php": "PHP",
    ".kt": "Kotlin",
    ".kts": "Kotlin",
}

SUPPORTED_PHASE6 = {"Python", "C#", "JavaScript", "TypeScript", "Java"}


@dataclass(frozen=True)
class LanguageStats:
    language: str
    file_count: int
    total_lines: int


def detect_language(path: str) -> str | None:
    suffix = "." + path.rsplit(".", 1)[-1].lower() if "." in path else ""
    return EXTENSION_LANGUAGE.get(suffix)


def summarize_languages(files: list[DiscoveredFile]) -> list[LanguageStats]:
    counts: Counter[str] = Counter()
    lines: dict[str, int] = defaultdict(int)
    for item in files:
        language = detect_language(item.relative_path)
        if not language:
            continue
        counts[language] += 1
        try:
            text = item.path.read_text(encoding="utf-8", errors="ignore")
            lines[language] += text.count("\n") + (1 if text and not text.endswith("\n") else 0)
        except OSError:
            continue
    return [
        LanguageStats(language=language, file_count=counts[language], total_lines=lines[language])
        for language in sorted(counts.keys())
    ]
