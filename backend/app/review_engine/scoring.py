"""Deterministic quality scoring from normalized findings."""

from __future__ import annotations

from dataclasses import dataclass

from app.review_engine.findings import NormalizedFinding

CATEGORY_DIMENSION = {
    "Security": "security",
    "Bug": "reliability",
    "Performance": "performance",
    "Architecture": "architecture",
    "Quality": "maintainability",
    "Documentation": "maintainability",
    "Testing": "testing",
}

SEVERITY_PENALTY = {
    "CRITICAL": 2.5,
    "HIGH": 1.5,
    "MEDIUM": 0.8,
    "LOW": 0.35,
    "INFO": 0.1,
}


@dataclass(frozen=True)
class QualityScores:
    overall_score: float
    security_score: float
    reliability_score: float
    performance_score: float
    architecture_score: float
    maintainability_score: float
    testing_score: float


def _dimension_score(findings: list[NormalizedFinding], dimension: str) -> float:
    penalty = 0.0
    for finding in findings:
        mapped = CATEGORY_DIMENSION.get(finding.category, "maintainability")
        if mapped != dimension:
            continue
        base = SEVERITY_PENALTY.get(finding.severity, 0.2)
        confidence = finding.confidence if finding.confidence is not None else 0.75
        # Higher confidence increases penalty weight slightly.
        penalty += base * (0.7 + 0.3 * max(0.0, min(confidence, 1.0)))
    return round(max(0.0, 10.0 - penalty), 2)


def calculate_quality_scores(findings: list[NormalizedFinding]) -> QualityScores:
    """
    Deterministic 0–10 scores.

    Formula:
      dimension = max(0, 10 - Σ severity_penalty * confidence_weight)
      overall = weighted average of dimensions
    """
    security = _dimension_score(findings, "security")
    reliability = _dimension_score(findings, "reliability")
    performance = _dimension_score(findings, "performance")
    architecture = _dimension_score(findings, "architecture")
    maintainability = _dimension_score(findings, "maintainability")
    testing = _dimension_score(findings, "testing")

    overall = round(
        (
            security * 0.25
            + reliability * 0.2
            + performance * 0.15
            + architecture * 0.15
            + maintainability * 0.15
            + testing * 0.1
        ),
        2,
    )
    return QualityScores(
        overall_score=overall,
        security_score=security,
        reliability_score=reliability,
        performance_score=performance,
        architecture_score=architecture,
        maintainability_score=maintainability,
        testing_score=testing,
    )


def count_by_severity(findings: list[NormalizedFinding]) -> dict[str, int]:
    counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0, "INFO": 0}
    for finding in findings:
        if finding.severity in counts:
            counts[finding.severity] += 1
    return counts
