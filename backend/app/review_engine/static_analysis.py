"""Static analysis framework and heuristic analyzers."""

from __future__ import annotations

import abc
import json
import re
import shutil
import subprocess
from pathlib import Path

from app.review_engine.discovery import DiscoveredFile
from app.review_engine.findings import NormalizedFinding
from app.review_engine.languages import detect_language


class StaticAnalyzer(abc.ABC):
    name: str
    available: bool = True

    @abc.abstractmethod
    def analyze(self, files: list[DiscoveredFile], source_root: Path) -> list[NormalizedFinding]:
        raise NotImplementedError


class HeuristicPatternAnalyzer(StaticAnalyzer):
    """Safe, dependency-free pattern checks installed with the worker."""

    name = "heuristic"

    PATTERNS: list[tuple[str, str, str, str, str, float]] = [
        # rule_id, severity, category, title, regex, confidence
        (
            "SEC001",
            "CRITICAL",
            "Security",
            "Hardcoded secret candidate",
            r"(?i)(api[_-]?key|secret|password|token)\s*=\s*['\"][^'\"]{8,}['\"]",
            0.8,
        ),
        (
            "SEC002",
            "HIGH",
            "Security",
            "Possible SQL injection via string formatting",
            r"(?i)(execute|cursor\.execute|query)\s*\(\s*[f\"'].*\{|%\s*\(|\+\s*\w+",
            0.65,
        ),
        (
            "SEC003",
            "HIGH",
            "Security",
            "Unsafe shell invocation",
            r"(?i)(os\.system|subprocess\.(call|run|Popen)|Runtime\.getRuntime\(\)\.exec|Process\.Start)\s*\(",
            0.7,
        ),
        (
            "BUG001",
            "MEDIUM",
            "Bug",
            "Bare except clause",
            r"except\s*:",
            0.85,
        ),
        (
            "PERF001",
            "MEDIUM",
            "Performance",
            "Potential N+1 loop query pattern",
            r"for\s+\w+\s+in\s+.+:\s*$",
            0.4,
        ),
        (
            "QUAL001",
            "LOW",
            "Quality",
            "TODO left in source",
            r"\bTODO\b|\bFIXME\b",
            0.9,
        ),
        (
            "DOC001",
            "INFO",
            "Documentation",
            "Public function may lack docstring",
            r"^def\s+[a-zA-Z_]",
            0.35,
        ),
    ]

    def analyze(self, files: list[DiscoveredFile], source_root: Path) -> list[NormalizedFinding]:
        findings: list[NormalizedFinding] = []
        for item in files:
            language = detect_language(item.relative_path)
            if language is None:
                continue
            try:
                text = item.path.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            lines = text.splitlines()
            for idx, line in enumerate(lines, start=1):
                for rule_id, severity, category, title, pattern, confidence in self.PATTERNS:
                    if rule_id == "DOC001" and language != "Python":
                        continue
                    if rule_id == "BUG001" and language != "Python":
                        continue
                    if not re.search(pattern, line):
                        continue
                    if rule_id == "PERF001":
                        # Only flag if next few lines look like DB/query calls.
                        window = "\n".join(lines[idx : idx + 4])
                        if not re.search(r"(?i)(query|execute|find\(|fetch|select )", window):
                            continue
                    findings.append(
                        NormalizedFinding(
                            file_path=item.relative_path,
                            line_number=idx,
                            end_line=idx,
                            severity=severity,
                            category=category,
                            rule_id=rule_id,
                            title=title,
                            description=f"{title} detected by heuristic analyzer on line {idx}.",
                            why_it_matters="May introduce defects, vulnerabilities, or maintainability risk.",
                            recommendation="Review this line and apply a safer, clearer pattern.",
                            original_code=line.strip()[:400],
                            confidence=confidence,
                            source="STATIC_ANALYZER",
                        )
                    )
        return findings


class RuffAnalyzer(StaticAnalyzer):
    name = "ruff"

    def __init__(self) -> None:
        self.available = shutil.which("ruff") is not None

    def analyze(self, files: list[DiscoveredFile], source_root: Path) -> list[NormalizedFinding]:
        if not self.available:
            return []
        py_files = [f for f in files if f.relative_path.endswith(".py")]
        if not py_files:
            return []
        try:
            result = subprocess.run(
                ["ruff", "check", "--output-format", "json", str(source_root)],
                capture_output=True,
                text=True,
                timeout=60,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired):
            return []
        findings: list[NormalizedFinding] = []
        try:
            payload = json.loads(result.stdout or "[]")
        except json.JSONDecodeError:
            return []
        for item in payload:
            filename = item.get("filename") or ""
            try:
                rel = str(Path(filename).resolve().relative_to(source_root.resolve())).replace("\\", "/")
            except Exception:
                continue
            severity = "MEDIUM"
            code = item.get("code") or "RUFF"
            if str(code).startswith("S"):
                severity = "HIGH"
                category = "Security"
            else:
                category = "Quality"
            loc = item.get("location") or {}
            row = loc.get("row")
            findings.append(
                NormalizedFinding(
                    file_path=rel,
                    line_number=row,
                    end_line=(item.get("end_location") or {}).get("row") or row,
                    severity=severity,
                    category=category,
                    rule_id=str(code),
                    title=item.get("message") or "Ruff finding",
                    description=item.get("message") or "Ruff static analysis finding.",
                    confidence=0.9,
                    source="STATIC_ANALYZER",
                )
            )
        return findings


def run_static_analyzers(
    files: list[DiscoveredFile],
    source_root: Path,
) -> tuple[list[NormalizedFinding], list[str]]:
    analyzers: list[StaticAnalyzer] = [HeuristicPatternAnalyzer(), RuffAnalyzer()]
    findings: list[NormalizedFinding] = []
    unavailable: list[str] = []
    for analyzer in analyzers:
        if not analyzer.available:
            unavailable.append(analyzer.name)
            continue
        findings.extend(analyzer.analyze(files, source_root))
    return findings, unavailable
