"""AI service client used by the review worker."""

from __future__ import annotations

from typing import Any

import httpx

from app.core.config import get_settings
from app.core.logging import get_logger
from app.review_engine.chunking import CodeChunk
from app.review_engine.findings import NormalizedFinding

logger = get_logger(__name__)


def call_ai_analysis(
    *,
    review_id: str,
    project_id: str,
    categories: list[str],
    chunks: list[CodeChunk],
    static_findings: list[NormalizedFinding],
) -> tuple[list[NormalizedFinding], bool, str | None]:
    """
    Call the AI service analyze endpoint.

    Returns (findings, available, error_message).
    """
    settings = get_settings()
    payload = {
        "review_id": review_id,
        "project_id": project_id,
        "categories": categories,
        "chunks": [
            {
                "file_path": chunk.file_path,
                "language": chunk.language,
                "start_line": chunk.start_line,
                "end_line": chunk.end_line,
                "content": chunk.content,
            }
            for chunk in chunks
        ],
        "static_findings": [
            {
                "file_path": finding.file_path,
                "line_number": finding.line_number,
                "severity": finding.severity,
                "category": finding.category,
                "title": finding.title,
                "rule_id": finding.rule_id,
            }
            for finding in static_findings[:40]
        ],
    }
    try:
        headers = {}
        if settings.ai_service_token:
            headers["X-AI-Service-Token"] = settings.ai_service_token
        with httpx.Client(timeout=settings.ai_request_timeout_seconds) as client:
            response = client.post(
                f"{settings.ai_service_url.rstrip('/')}/api/v1/analyze",
                json=payload,
                headers=headers,
            )
        if response.status_code >= 400:
            logger.warning(
                "AI analyze failed status=%s review_id=%s",
                response.status_code,
                review_id,
            )
            return [], False, "AI analysis unavailable."
        data = response.json()
        if not data.get("available", True):
            return [], False, data.get("message") or "AI analysis unavailable."
        findings: list[NormalizedFinding] = []
        for item in data.get("findings") or []:
            findings.append(
                NormalizedFinding(
                    file_path=item["file_path"],
                    line_number=item.get("line_number"),
                    end_line=item.get("end_line"),
                    severity=item["severity"],
                    category=item["category"],
                    rule_id=item.get("rule_id"),
                    title=item["title"],
                    description=item.get("description") or "",
                    why_it_matters=item.get("why_it_matters"),
                    recommendation=item.get("recommendation"),
                    original_code=item.get("original_code"),
                    suggested_code=item.get("suggested_code"),
                    confidence=float(item.get("confidence") or 0.5),
                    source="AI_AGENT",
                )
            )
        return findings, True, None
    except Exception as exc:  # noqa: BLE001
        logger.warning("AI analyze error review_id=%s err=%s", review_id, type(exc).__name__)
        return [], False, "AI analysis unavailable."
