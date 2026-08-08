"""Normalized finding dataclasses and helpers."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from hashlib import sha1


@dataclass
class NormalizedFinding:
    file_path: str
    line_number: int | None
    end_line: int | None
    severity: str
    category: str
    rule_id: str | None
    title: str
    description: str
    why_it_matters: str | None = None
    recommendation: str | None = None
    original_code: str | None = None
    suggested_code: str | None = None
    confidence: float | None = None
    source: str = "STATIC_ANALYZER"

    def fingerprint(self) -> str:
        key = "|".join(
            [
                self.file_path,
                str(self.line_number or 0),
                self.category,
                self.rule_id or "",
                self.title.strip().lower(),
            ]
        )
        return sha1(key.encode("utf-8")).hexdigest()

    def to_dict(self) -> dict:
        return asdict(self)


SEVERITY_RANK = {
    "CRITICAL": 0,
    "HIGH": 1,
    "MEDIUM": 2,
    "LOW": 3,
    "INFO": 4,
}


def prioritize_findings(findings: list[NormalizedFinding]) -> list[NormalizedFinding]:
    return sorted(
        findings,
        key=lambda item: (
            SEVERITY_RANK.get(item.severity, 99),
            -(item.confidence if item.confidence is not None else 0.0),
            item.file_path,
            item.line_number or 0,
        ),
    )


def deduplicate_findings(findings: list[NormalizedFinding]) -> list[NormalizedFinding]:
    seen: set[str] = set()
    unique: list[NormalizedFinding] = []
    for finding in prioritize_findings(findings):
        fp = finding.fingerprint()
        if fp in seen:
            continue
        seen.add(fp)
        unique.append(finding)
    return unique
