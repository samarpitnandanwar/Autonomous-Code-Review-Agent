"""AI analysis request/response schemas."""

from __future__ import annotations

from pydantic import BaseModel, Field


class CodeChunkIn(BaseModel):
    file_path: str
    language: str
    start_line: int
    end_line: int
    content: str = Field(max_length=50_000)


class StaticFindingIn(BaseModel):
    file_path: str
    line_number: int | None = None
    severity: str
    category: str
    title: str
    rule_id: str | None = None


class AnalyzeRequest(BaseModel):
    review_id: str
    project_id: str
    categories: list[str] = Field(default_factory=list)
    chunks: list[CodeChunkIn] = Field(default_factory=list)
    static_findings: list[StaticFindingIn] = Field(default_factory=list)


class AgentFinding(BaseModel):
    file_path: str
    line_number: int | None = None
    end_line: int | None = None
    severity: str
    category: str
    rule_id: str | None = None
    title: str
    description: str
    why_it_matters: str | None = None
    recommendation: str | None = None
    original_code: str | None = None
    suggested_code: str | None = None
    confidence: float = Field(ge=0.0, le=1.0)
    agent: str


class AnalyzeResponse(BaseModel):
    available: bool
    message: str | None = None
    findings: list[AgentFinding] = Field(default_factory=list)
