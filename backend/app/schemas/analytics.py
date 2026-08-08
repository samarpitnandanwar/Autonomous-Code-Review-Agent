"""Analytics and reports schemas."""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class AnalyticsFilters(BaseModel):
    range: Literal["7d", "30d", "90d", "6m", "12m", "custom"] = "30d"
    project_id: UUID | None = None
    start: date | None = None
    end: date | None = None


class ReportSummary(BaseModel):
    overall_quality_score: float | None = None
    reviews_completed: int = 0
    reviews_failed: int = 0
    reviews_started: int = 0
    critical_findings: int = 0
    high_findings: int = 0
    medium_findings: int = 0
    low_findings: int = 0
    info_findings: int = 0
    security_score: float | None = None
    average_review_duration_seconds: float | None = None
    projects_count: int = 0
    has_data: bool = False
    start_date: date
    end_date: date
    project_id: UUID | None = None


class QualityTrendPoint(BaseModel):
    date: str
    score: float


class ReviewActivityPoint(BaseModel):
    date: str
    started: int = 0
    completed: int = 0
    failed: int = 0


class FindingTrendPoint(BaseModel):
    date: str
    critical: int = 0
    high: int = 0
    medium: int = 0
    low: int = 0
    info: int = 0


class NamedCount(BaseModel):
    name: str
    value: int
    color: str | None = None


class ScoreBreakdown(BaseModel):
    overall: float | None = None
    security: float | None = None
    reliability: float | None = None
    performance: float | None = None
    architecture: float | None = None
    maintainability: float | None = None
    testing: float | None = None


class SecurityAnalytics(BaseModel):
    security_score: float | None = None
    critical_security_findings: int = 0
    high_security_findings: int = 0
    security_findings_total: int = 0
    trend: list[FindingTrendPoint] = Field(default_factory=list)


class ProjectComparisonItem(BaseModel):
    project_id: UUID
    project_name: str
    quality_score: float | None = None
    security_score: float | None = None
    reviews_count: int = 0
    critical_count: int = 0
    high_count: int = 0
    last_review_at: datetime | None = None
    health: str = "no_data"


class HealthTrendPoint(BaseModel):
    date: str
    health: Literal["healthy", "warning", "critical", "no_data"]
    quality_score: float | None = None
    critical_count: int = 0


class SourceContribution(BaseModel):
    static_analyzer: int = 0
    ai_agent: int = 0
    ai_unavailable_reviews: int = 0


class RecentReviewItem(BaseModel):
    id: UUID
    project_id: UUID
    project_name: str
    status: str
    branch: str
    quality_score: float | None = None
    critical_count: int = 0
    high_count: int = 0
    findings_count: int = 0
    ai_analysis_available: bool = True
    completed_at: datetime | None = None
    created_at: datetime


class ReportsOverviewResponse(BaseModel):
    summary: ReportSummary
    quality_trend: list[QualityTrendPoint] = Field(default_factory=list)
    review_activity: list[ReviewActivityPoint] = Field(default_factory=list)
    finding_trend: list[FindingTrendPoint] = Field(default_factory=list)
    severity_distribution: list[NamedCount] = Field(default_factory=list)
    category_distribution: list[NamedCount] = Field(default_factory=list)
    score_breakdown: ScoreBreakdown
    security: SecurityAnalytics
    source_contribution: SourceContribution
    project_comparison: list[ProjectComparisonItem] = Field(default_factory=list)
    health_trend: list[HealthTrendPoint] = Field(default_factory=list)
    recent_reviews: list[RecentReviewItem] = Field(default_factory=list)
