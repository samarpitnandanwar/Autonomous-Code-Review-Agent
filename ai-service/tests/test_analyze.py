"""AI service analyze validation tests (no real OpenAI calls)."""

from app.agents.specialists import validate_agent_finding
from app.agents.coordinator import AICoordinator
from app.core.config import Settings
from app.schemas.analyze import AnalyzeRequest, CodeChunkIn


def test_validate_agent_finding_rejects_unknown_file() -> None:
    chunks = [
        CodeChunkIn(
            file_path="app.py",
            language="Python",
            start_line=1,
            end_line=10,
            content="print('x')\n",
        )
    ]
    result = validate_agent_finding(
        {
            "file_path": "missing.py",
            "line_number": 1,
            "severity": "HIGH",
            "title": "Issue",
            "description": "desc",
            "confidence": 0.8,
        },
        category="Security",
        agent="security",
        chunks=chunks,
    )
    assert result is None


def test_validate_agent_finding_accepts_valid() -> None:
    chunks = [
        CodeChunkIn(
            file_path="app.py",
            language="Python",
            start_line=1,
            end_line=10,
            content="password = 'secret'\n",
        )
    ]
    result = validate_agent_finding(
        {
            "file_path": "app.py",
            "line_number": 1,
            "severity": "CRITICAL",
            "title": "Hardcoded secret",
            "description": "secret in source",
            "confidence": 0.9,
        },
        category="Security",
        agent="security",
        chunks=chunks,
    )
    assert result is not None
    assert result.confidence == 0.9


def test_coordinator_unavailable_without_openai() -> None:
    settings = Settings(openai_api_key="")
    coordinator = AICoordinator(settings)
    response = coordinator.analyze(
        AnalyzeRequest(
            review_id="r1",
            project_id="p1",
            categories=["Security"],
            chunks=[
                CodeChunkIn(
                    file_path="app.py",
                    language="Python",
                    start_line=1,
                    end_line=1,
                    content="x=1\n",
                )
            ],
        )
    )
    assert response.available is False
    assert response.findings == []
