"""Specialized AI agent prompts and offline-safe fallbacks."""

from __future__ import annotations

import json
import re
from typing import Any

from app.core.config import Settings
from app.schemas.analyze import AgentFinding, CodeChunkIn

AGENT_SPECS: dict[str, dict[str, str]] = {
    "Bug": {
        "name": "bug",
        "system": (
            "You are the Bug Detection Agent for CodeGuardian AI. "
            "Analyze only the supplied source chunks. Look for logic errors, null/None issues, "
            "incorrect conditions, edge cases, exception handling, and resource problems. "
            "Do not invent file paths or line numbers. Do not report style preferences as bugs. "
            "Return JSON: {\"findings\":[...]} where each finding has "
            "file_path,line_number,end_line,severity,title,description,why_it_matters,"
            "recommendation,original_code,suggested_code,confidence."
        ),
    },
    "Security": {
        "name": "security",
        "system": (
            "You are the Security Agent for CodeGuardian AI. "
            "Look for SQL injection, command injection, path traversal, hardcoded secrets, "
            "unsafe deserialization, authz issues, SSRF/XSS patterns. "
            "Only report issues with evidence in the supplied code. "
            "Do not invent locations. Return structured JSON findings with confidence."
        ),
    },
    "Performance": {
        "name": "performance",
        "system": (
            "You are the Performance Agent for CodeGuardian AI. "
            "Look for inefficient loops, N+1 patterns, repeated work, blocking calls, "
            "and obvious algorithmic issues. Avoid speculative micro-optimizations. "
            "Only use supplied code. Return structured JSON findings."
        ),
    },
    "Architecture": {
        "name": "architecture",
        "system": (
            "You are the Architecture Agent for CodeGuardian AI. "
            "Look for strong coupling, layer violations, duplicated responsibilities, "
            "poor separation of concerns, and circular dependency signals. "
            "Require evidence. Return structured JSON findings."
        ),
    },
    "Quality": {
        "name": "code_quality",
        "system": (
            "You are the Code Quality Agent for CodeGuardian AI. "
            "Look for duplication, complex functions, dead code, poor error handling, "
            "and maintainability issues. Avoid noisy style nits. Return structured JSON findings."
        ),
    },
    "Documentation": {
        "name": "documentation",
        "system": (
            "You are the Documentation Agent for CodeGuardian AI. "
            "Flag missing docs on important public APIs and unclear complex logic. "
            "Do not require comments for obvious code. Return structured JSON findings."
        ),
    },
    "Testing": {
        "name": "testing",
        "system": (
            "You are the Testing Agent for CodeGuardian AI. "
            "Look for missing tests around critical logic and weak assertions when tests are present. "
            "Do not claim a project has no tests without evidence. Return structured JSON findings."
        ),
    },
}


def _chunk_index(chunks: list[CodeChunkIn]) -> dict[str, list[CodeChunkIn]]:
    index: dict[str, list[CodeChunkIn]] = {}
    for chunk in chunks:
        index.setdefault(chunk.file_path, []).append(chunk)
    return index


def validate_agent_finding(
    raw: dict[str, Any],
    *,
    category: str,
    agent: str,
    chunks: list[CodeChunkIn],
) -> AgentFinding | None:
    try:
        finding = AgentFinding(
            file_path=str(raw["file_path"]),
            line_number=raw.get("line_number"),
            end_line=raw.get("end_line"),
            severity=str(raw.get("severity", "MEDIUM")).upper(),
            category=category,
            rule_id=raw.get("rule_id"),
            title=str(raw["title"])[:300],
            description=str(raw.get("description") or ""),
            why_it_matters=raw.get("why_it_matters"),
            recommendation=raw.get("recommendation"),
            original_code=raw.get("original_code"),
            suggested_code=raw.get("suggested_code"),
            confidence=float(raw.get("confidence", 0.5)),
            agent=agent,
        )
    except Exception:
        return None

    if finding.severity not in {"CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"}:
        return None
    known_files = {chunk.file_path for chunk in chunks}
    if finding.file_path not in known_files:
        return None
    # Clamp line numbers to known chunk ranges when possible.
    for chunk in chunks:
        if chunk.file_path != finding.file_path:
            continue
        if finding.line_number is None:
            finding.line_number = chunk.start_line
            finding.end_line = chunk.end_line
            break
        if chunk.start_line <= finding.line_number <= chunk.end_line:
            break
    else:
        # line not in any chunk for file
        if finding.line_number is not None:
            return None
    finding.confidence = max(0.0, min(1.0, finding.confidence))
    return finding


def offline_agent_findings(
    category: str,
    chunks: list[CodeChunkIn],
) -> list[AgentFinding]:
    """Deterministic offline agent used only when OpenAI is configured unavailable.

    Returns empty list — callers must mark AI unavailable instead of pretending.
    Kept as extension point for future local models.
    """
    _ = (category, chunks)
    return []


def run_openai_agent(
    settings: Settings,
    category: str,
    chunks: list[CodeChunkIn],
) -> list[AgentFinding]:
    if not settings.openai_configured:
        return []

    spec = AGENT_SPECS.get(category)
    if spec is None:
        return []

    # Lazy import so tests without openai still collect.
    from langchain_openai import ChatOpenAI
    from langchain_core.messages import HumanMessage, SystemMessage

    model = ChatOpenAI(
        api_key=settings.openai_api_key,
        model=settings.openai_model,
        temperature=0.1,
    )
    context = [
        {
            "file_path": chunk.file_path,
            "language": chunk.language,
            "start_line": chunk.start_line,
            "end_line": chunk.end_line,
            "content": chunk.content[:4000],
        }
        for chunk in chunks[:12]
    ]
    messages = [
        SystemMessage(content=spec["system"]),
        HumanMessage(
            content=(
                "Analyze these code chunks and return JSON only.\n"
                + json.dumps({"chunks": context})
            )
        ),
    ]
    response = model.invoke(messages)
    content = getattr(response, "content", "") or ""
    match = re.search(r"\{.*\}", content, flags=re.DOTALL)
    if not match:
        return []
    try:
        payload = json.loads(match.group(0))
    except json.JSONDecodeError:
        return []
    findings: list[AgentFinding] = []
    for item in payload.get("findings") or []:
        if not isinstance(item, dict):
            continue
        validated = validate_agent_finding(
            item, category=category, agent=spec["name"], chunks=chunks
        )
        if validated is not None:
            findings.append(validated)
    return findings
