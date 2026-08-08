"""Project and dashboard Pydantic schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator

from app.models.enums import (
    FindingSeverity,
    ProjectHealthStatus,
    ProjectLifecycleStatus,
    RepositoryProvider,
    ReviewStatus,
)


class ProjectCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    repository_url: str | None = Field(default=None, max_length=500)
    repository_provider: RepositoryProvider = RepositoryProvider.GITHUB
    default_branch: str = Field(default="main", min_length=1, max_length=200)
    primary_language: str | None = Field(default=None, max_length=100)

    @field_validator("name", "default_branch")
    @classmethod
    def strip_required(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("This field is required.")
        return cleaned

    @field_validator("repository_url")
    @classmethod
    def validate_repository_url(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            return None
        if "://" in cleaned:
            # Validate absolute URLs when a scheme is present.
            HttpUrl(cleaned)
            return cleaned
        # Allow shorthand like github.com/org/repo for future provider wiring.
        if " " in cleaned:
            raise ValueError("Repository URL cannot contain spaces.")
        return cleaned


class ProjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    description: str | None
    repository_url: str | None
    repository_provider: RepositoryProvider
    default_branch: str
    primary_language: str | None
    status: ProjectLifecycleStatus
    health: ProjectHealthStatus
    quality_score: float | None
    security_score: int | None
    open_issues: int
    last_review_at: datetime | None
    created_at: datetime
    updated_at: datetime


class PaginatedProjectsResponse(BaseModel):
    items: list[ProjectResponse]
    total: int
    page: int
    page_size: int


class ReviewFindingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    file_path: str
    line_number: int | None
    end_line: int | None
    severity: FindingSeverity
    category: str
    title: str
    description: str
    created_at: datetime


class ReviewResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID
    project_name: str
    status: ReviewStatus
    branch: str
    quality_score: float | None
    critical_count: int
    high_count: int
    medium_count: int
    low_count: int
    info_count: int
    findings_count: int
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime


class ReviewDetailResponse(ReviewResponse):
    findings: list[ReviewFindingResponse] = Field(default_factory=list)


class PaginatedReviewsResponse(BaseModel):
    items: list[ReviewResponse]
    total: int
    page: int
    page_size: int


class CreateDevReviewRequest(BaseModel):
    """Development helper — creates a sample completed review without AI."""

    branch: str | None = Field(default=None, max_length=200)
    with_sample_findings: bool = True


class QualityTrendPoint(BaseModel):
    date: str
    score: float


class ReviewActivityPoint(BaseModel):
    date: str
    reviews: int


class IssueDistributionItem(BaseModel):
    name: str
    value: int
    color: str


class ActivityItem(BaseModel):
    id: str
    title: str
    description: str
    timestamp: datetime
    type: Literal["review", "project", "finding"]


class DashboardSummaryResponse(BaseModel):
    total_projects: int
    total_reviews: int
    critical_issues: int
    average_quality_score: float | None
    recent_projects: list[ProjectResponse]
    quality_trend: list[QualityTrendPoint]
    issue_distribution: list[IssueDistributionItem]
    review_activity: list[ReviewActivityPoint]
    recent_reviews: list[ReviewResponse]
    activity: list[ActivityItem]
