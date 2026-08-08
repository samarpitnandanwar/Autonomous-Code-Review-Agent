"""Project and dashboard Pydantic schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.enums import (
    DEFAULT_REVIEW_CATEGORIES,
    FindingSeverity,
    ProjectActivityAction,
    ProjectHealthStatus,
    ProjectLifecycleStatus,
    ProjectVisibility,
    RepositoryProvider,
    ReviewStatus,
)

ALLOWED_SORT_FIELDS = {"created_at", "updated_at", "name", "last_review_at"}


def _validate_https_repository_url(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None
    lowered = cleaned.lower()
    if " " in cleaned:
        raise ValueError("Repository URL cannot contain spaces.")
    if lowered.startswith(("javascript:", "data:", "file:", "ftp:")):
        raise ValueError("Unsupported repository URL scheme.")
    if "://" in cleaned:
        if not lowered.startswith("https://"):
            raise ValueError("Repository URL must use HTTPS.")
        return cleaned
    # Allow shorthand github.com/org/repo — never fetched in Phase 5.
    if not any(cleaned.startswith(prefix) for prefix in ("github.com/", "dev.azure.com/", "gitlab.com/")):
        if "." not in cleaned.split("/")[0]:
            raise ValueError("Repository URL looks invalid.")
    return cleaned


class ProjectCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    repository_url: str | None = Field(default=None, max_length=500)
    repository_provider: RepositoryProvider = RepositoryProvider.NONE
    default_branch: str = Field(default="main", min_length=1, max_length=200)
    primary_language: str | None = Field(default=None, max_length=100)
    default_severity: FindingSeverity = FindingSeverity.INFO
    enabled_categories: list[str] = Field(default_factory=lambda: list(DEFAULT_REVIEW_CATEGORIES))
    organization_id: UUID | None = None
    visibility: ProjectVisibility = ProjectVisibility.PRIVATE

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
        return _validate_https_repository_url(value)

    @field_validator("enabled_categories")
    @classmethod
    def validate_categories(cls, value: list[str]) -> list[str]:
        allowed = set(DEFAULT_REVIEW_CATEGORIES)
        cleaned = [item.strip() for item in value if item and item.strip()]
        unknown = [item for item in cleaned if item not in allowed]
        if unknown:
            raise ValueError(f"Unknown review categories: {', '.join(unknown)}")
        return cleaned or list(DEFAULT_REVIEW_CATEGORIES)


class ProjectUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    repository_url: str | None = Field(default=None, max_length=500)
    repository_provider: RepositoryProvider | None = None
    default_branch: str | None = Field(default=None, min_length=1, max_length=200)
    primary_language: str | None = Field(default=None, max_length=100)
    default_severity: FindingSeverity | None = None
    enabled_categories: list[str] | None = None

    @field_validator("name", "default_branch")
    @classmethod
    def strip_optional(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("This field is required.")
        return cleaned

    @field_validator("repository_url")
    @classmethod
    def validate_repository_url(cls, value: str | None) -> str | None:
        return _validate_https_repository_url(value)

    @field_validator("enabled_categories")
    @classmethod
    def validate_categories(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        allowed = set(DEFAULT_REVIEW_CATEGORIES)
        cleaned = [item.strip() for item in value if item and item.strip()]
        unknown = [item for item in cleaned if item not in allowed]
        if unknown:
            raise ValueError(f"Unknown review categories: {', '.join(unknown)}")
        return cleaned


class ProjectDeleteRequest(BaseModel):
    confirmation_name: str = Field(min_length=1, max_length=200)


class StartReviewRequest(BaseModel):
    branch: str | None = Field(default=None, max_length=200)
    categories: list[str] | None = None
    with_sample_findings: bool = False

    @field_validator("categories")
    @classmethod
    def validate_categories(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        allowed = set(DEFAULT_REVIEW_CATEGORIES)
        cleaned = [item.strip() for item in value if item and item.strip()]
        unknown = [item for item in cleaned if item not in allowed]
        if unknown:
            raise ValueError(f"Unknown review categories: {', '.join(unknown)}")
        return cleaned


class CreateDevReviewRequest(BaseModel):
    """Development helper that still creates sample findings synchronously."""

    branch: str | None = Field(default=None, max_length=200)
    with_sample_findings: bool = True
    categories: list[str] | None = None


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
    security_issues: int
    total_reviews: int
    last_review_at: datetime | None
    archived_at: datetime | None
    default_severity: FindingSeverity
    enabled_categories: list[str]
    provider_status: str
    organization_id: UUID
    visibility: ProjectVisibility
    github_owner: str | None = None
    github_repo: str | None = None
    github_repo_id: str | None = None
    last_analyzed_commit: str | None = None
    azure_organization: str | None = None
    azure_project: str | None = None
    azure_project_id: str | None = None
    azure_repository_id: str | None = None
    azure_repository_name: str | None = None
    created_at: datetime
    updated_at: datetime


class PaginatedProjectsResponse(BaseModel):
    items: list[ProjectResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class ReviewFindingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    review_id: UUID
    file_path: str
    line_number: int | None
    end_line: int | None
    severity: FindingSeverity
    category: str
    rule_id: str | None = None
    title: str
    description: str
    why_it_matters: str | None = None
    recommendation: str | None = None
    original_code: str | None = None
    suggested_code: str | None = None
    confidence: float | None = None
    source: str = "STATIC_ANALYZER"
    created_at: datetime


class ReviewResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID
    project_name: str
    status: ReviewStatus
    branch: str
    commit_sha: str | None = None
    source_provider: str | None = None
    repository_full_name: str | None = None
    quality_score: float | None
    security_score: float | None = None
    reliability_score: float | None = None
    performance_score: float | None = None
    architecture_score: float | None = None
    maintainability_score: float | None = None
    testing_score: float | None = None
    critical_count: int
    high_count: int
    medium_count: int
    low_count: int
    info_count: int
    findings_count: int
    progress_message: str | None = None
    error_message: str | None = None
    language_summary: dict | None = None
    ai_analysis_available: bool = True
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime


class ReviewDetailResponse(ReviewResponse):
    findings: list[ReviewFindingResponse] = Field(default_factory=list)
    source_file_count: int = 0


class ReviewFileMeta(BaseModel):
    path: str
    language: str | None = None
    size: int | None = None
    line_count: int | None = None


class ReviewFileListResponse(BaseModel):
    review_id: UUID
    files: list[ReviewFileMeta] = Field(default_factory=list)


class ReviewFileContentResponse(BaseModel):
    path: str
    language: str | None = None
    content: str
    size: int
    truncated: bool = False


class PaginatedReviewsResponse(BaseModel):
    items: list[ReviewResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class PaginatedFindingsResponse(BaseModel):
    items: list[ReviewFindingResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class ProjectActivityResponse(BaseModel):
    id: UUID
    project_id: UUID
    actor_id: UUID | None
    action: ProjectActivityAction
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class PaginatedActivityResponse(BaseModel):
    items: list[ProjectActivityResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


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


class ZipUploadMetaResponse(BaseModel):
    storage_key: str
    entry_count: int
    uncompressed_size: int
    filenames: list[str]
    message: str
