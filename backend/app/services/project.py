"""Project and dashboard services."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, ValidationAppError
from app.models.enums import (
    FindingCategory,
    FindingSeverity,
    ProjectHealthStatus,
    ProjectLifecycleStatus,
    RepositoryProvider,
    ReviewStatus,
)
from app.models.project import Project
from app.models.review import Review
from app.models.user import User
from app.repositories.project import ProjectRepository
from app.repositories.review import ReviewRepository
from app.schemas.project import (
    ActivityItem,
    CreateDevReviewRequest,
    DashboardSummaryResponse,
    IssueDistributionItem,
    PaginatedProjectsResponse,
    PaginatedReviewsResponse,
    ProjectCreateRequest,
    ProjectResponse,
    QualityTrendPoint,
    ReviewActivityPoint,
    ReviewDetailResponse,
    ReviewFindingResponse,
    ReviewResponse,
)

CATEGORY_COLORS = {
    "Security": "#EF4444",
    "Bugs": "#F59E0B",
    "Bug": "#F59E0B",
    "Performance": "#3B82F6",
    "Architecture": "#A78BFA",
    "Quality": "#22C55E",
    "Documentation": "#94A3B8",
}


def _latest_completed_review(project: Project) -> Review | None:
    completed = [
        review
        for review in project.reviews
        if review.status == ReviewStatus.COMPLETED.value
    ]
    if not completed:
        return None
    return sorted(
        completed,
        key=lambda item: item.completed_at or item.created_at,
        reverse=True,
    )[0]


def compute_project_health(project: Project) -> ProjectHealthStatus:
    latest = _latest_completed_review(project)
    if latest is None:
        return ProjectHealthStatus.INACTIVE
    if latest.critical_count > 0 or (latest.quality_score is not None and latest.quality_score < 6):
        return ProjectHealthStatus.CRITICAL
    if latest.high_count > 0 or (latest.quality_score is not None and latest.quality_score < 8):
        return ProjectHealthStatus.AT_RISK
    return ProjectHealthStatus.HEALTHY


def serialize_project(project: Project) -> ProjectResponse:
    latest = _latest_completed_review(project)
    open_issues = latest.findings_count if latest else 0
    security_score = None
    if latest is not None:
        # Simple derived security score for dashboard cards.
        security_score = max(0, 100 - (latest.critical_count * 15 + latest.high_count * 5))

    return ProjectResponse(
        id=project.id,
        name=project.name,
        description=project.description,
        repository_url=project.repository_url,
        repository_provider=RepositoryProvider(project.repository_provider),
        default_branch=project.default_branch,
        primary_language=project.primary_language,
        status=ProjectLifecycleStatus(project.status),
        health=compute_project_health(project),
        quality_score=latest.quality_score if latest else None,
        security_score=security_score,
        open_issues=open_issues,
        last_review_at=project.last_review_at,
        created_at=project.created_at,
        updated_at=project.updated_at,
    )


def serialize_review(review: Review) -> ReviewResponse:
    return ReviewResponse(
        id=review.id,
        project_id=review.project_id,
        project_name=review.project.name if review.project else "Unknown",
        status=ReviewStatus(review.status),
        branch=review.branch,
        quality_score=review.quality_score,
        critical_count=review.critical_count,
        high_count=review.high_count,
        medium_count=review.medium_count,
        low_count=review.low_count,
        info_count=review.info_count,
        findings_count=review.findings_count,
        started_at=review.started_at,
        completed_at=review.completed_at,
        created_at=review.created_at,
    )


def serialize_review_detail(review: Review) -> ReviewDetailResponse:
    base = serialize_review(review)
    return ReviewDetailResponse(
        **base.model_dump(),
        findings=[
            ReviewFindingResponse.model_validate(finding) for finding in review.findings
        ],
    )


class ProjectService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.projects = ProjectRepository(db)
        self.reviews = ReviewRepository(db)

    def create_project(self, owner: User, payload: ProjectCreateRequest) -> ProjectResponse:
        project = self.projects.create(
            name=payload.name,
            description=payload.description,
            repository_url=payload.repository_url,
            repository_provider=payload.repository_provider.value,
            default_branch=payload.default_branch,
            primary_language=payload.primary_language,
            owner_id=owner.id,
            status=ProjectLifecycleStatus.ACTIVE.value,
        )
        self.db.commit()
        self.db.refresh(project)
        project = self.projects.get_owned(project.id, owner.id)
        assert project is not None
        return serialize_project(project)

    def list_projects(
        self,
        owner: User,
        *,
        search: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> PaginatedProjectsResponse:
        page = max(page, 1)
        page_size = min(max(page_size, 1), 100)
        items, total = self.projects.list_owned(
            owner.id,
            search=search,
            page=page,
            page_size=page_size,
        )
        return PaginatedProjectsResponse(
            items=[serialize_project(item) for item in items],
            total=total,
            page=page,
            page_size=page_size,
        )

    def get_project(self, owner: User, project_id: UUID) -> ProjectResponse:
        project = self.projects.get_owned(project_id, owner.id)
        if project is None:
            raise NotFoundError("Project not found.")
        return serialize_project(project)

    def list_project_reviews(
        self,
        owner: User,
        project_id: UUID,
        *,
        page: int = 1,
        page_size: int = 20,
    ) -> PaginatedReviewsResponse:
        project = self.projects.get_owned(project_id, owner.id)
        if project is None:
            raise NotFoundError("Project not found.")
        return self.list_reviews(owner, project_id=project_id, page=page, page_size=page_size)

    def list_reviews(
        self,
        owner: User,
        *,
        project_id: UUID | None = None,
        status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> PaginatedReviewsResponse:
        page = max(page, 1)
        page_size = min(max(page_size, 1), 100)
        if status and status not in {item.value for item in ReviewStatus}:
            raise ValidationAppError("Invalid review status.")
        items, total = self.reviews.list_for_owner(
            owner.id,
            project_id=project_id,
            status=status,
            page=page,
            page_size=page_size,
        )
        return PaginatedReviewsResponse(
            items=[serialize_review(item) for item in items],
            total=total,
            page=page,
            page_size=page_size,
        )

    def get_review(self, owner: User, review_id: UUID) -> ReviewDetailResponse:
        review = self.reviews.get_owned(review_id, owner.id)
        if review is None:
            raise NotFoundError("Review not found.")
        return serialize_review_detail(review)

    def create_dev_review(
        self,
        owner: User,
        project_id: UUID,
        payload: CreateDevReviewRequest,
    ) -> ReviewDetailResponse:
        """Create a completed sample review for local development (Phase 4 only)."""
        project = self.projects.get_owned(project_id, owner.id)
        if project is None:
            raise NotFoundError("Project not found.")

        now = datetime.now(UTC)
        findings_spec = []
        if payload.with_sample_findings:
            findings_spec = [
                (
                    FindingSeverity.CRITICAL,
                    FindingCategory.SECURITY,
                    "Hardcoded secret detected",
                    "src/config/settings.py",
                    42,
                    "A credential appears to be embedded in source.",
                ),
                (
                    FindingSeverity.HIGH,
                    FindingCategory.PERFORMANCE,
                    "N+1 query pattern",
                    "src/services/orders.py",
                    88,
                    "Related records are loaded inside a loop.",
                ),
                (
                    FindingSeverity.MEDIUM,
                    FindingCategory.BUG,
                    "Missing null check",
                    "src/api/handlers.py",
                    15,
                    "Optional value may be None before dereference.",
                ),
                (
                    FindingSeverity.LOW,
                    FindingCategory.QUALITY,
                    "Function exceeds complexity threshold",
                    "src/utils/helpers.py",
                    120,
                    "Consider decomposing this function.",
                ),
                (
                    FindingSeverity.INFO,
                    FindingCategory.DOCUMENTATION,
                    "Public API missing docstring",
                    "src/api/routes.py",
                    10,
                    "Document exported endpoints for consumers.",
                ),
            ]

        counts = {
            FindingSeverity.CRITICAL.value: 0,
            FindingSeverity.HIGH.value: 0,
            FindingSeverity.MEDIUM.value: 0,
            FindingSeverity.LOW.value: 0,
            FindingSeverity.INFO.value: 0,
        }
        for severity, *_ in findings_spec:
            counts[severity.value] += 1

        penalty = (
            counts[FindingSeverity.CRITICAL.value] * 1.2
            + counts[FindingSeverity.HIGH.value] * 0.6
            + counts[FindingSeverity.MEDIUM.value] * 0.3
            + counts[FindingSeverity.LOW.value] * 0.1
        )
        quality_score = round(max(0.0, 10.0 - penalty), 1)

        review = self.reviews.create(
            project_id=project.id,
            status=ReviewStatus.COMPLETED.value,
            branch=(payload.branch or project.default_branch).strip() or project.default_branch,
            quality_score=quality_score,
            critical_count=counts[FindingSeverity.CRITICAL.value],
            high_count=counts[FindingSeverity.HIGH.value],
            medium_count=counts[FindingSeverity.MEDIUM.value],
            low_count=counts[FindingSeverity.LOW.value],
            info_count=counts[FindingSeverity.INFO.value],
            started_at=now - timedelta(minutes=2),
            completed_at=now,
        )

        for severity, category, title, file_path, line, description in findings_spec:
            self.reviews.add_finding(
                review_id=review.id,
                file_path=file_path,
                line_number=line,
                end_line=line,
                severity=severity.value,
                category=category.value,
                title=title,
                description=description,
            )

        project.last_review_at = now
        self.projects.save(project)
        self.db.commit()

        created = self.reviews.get_owned(review.id, owner.id)
        assert created is not None
        return serialize_review_detail(created)

    def dashboard_summary(self, owner: User) -> DashboardSummaryResponse:
        recent_projects = [serialize_project(item) for item in self.projects.list_recent(owner.id)]
        recent_review_models = self.reviews.list_activity(owner.id, limit=6)
        recent_reviews = [serialize_review(item) for item in recent_review_models]

        trend_rows = self.reviews.quality_trend(owner.id)
        activity_rows = self.reviews.review_activity(owner.id)
        distribution_rows = self.reviews.issue_distribution(owner.id)

        # Fill last 7 days for charts when sparse.
        days = [(datetime.now(UTC) - timedelta(days=offset)).date().isoformat() for offset in range(6, -1, -1)]
        trend_map = dict(trend_rows)
        activity_map = dict(activity_rows)
        quality_trend = [
            QualityTrendPoint(date=day[-5:], score=trend_map[day])
            for day in days
            if day in trend_map
        ]
        review_activity = [
            ReviewActivityPoint(date=day[-5:], reviews=activity_map.get(day, 0))
            for day in days
        ]
        # Only keep activity days with data or all zeros if any reviews exist
        if not any(point.reviews for point in review_activity):
            review_activity = []

        issue_distribution = [
            IssueDistributionItem(
                name=name,
                value=value,
                color=CATEGORY_COLORS.get(name, "#94A3B8"),
            )
            for name, value in distribution_rows
        ]

        activity: list[ActivityItem] = []
        for review in recent_review_models:
            activity.append(
                ActivityItem(
                    id=str(review.id),
                    title=f"Review {review.status}",
                    description=f"{review.project.name} · {review.branch}",
                    timestamp=review.created_at,
                    type="review",
                )
            )
        for project in self.projects.list_recent(owner.id, limit=3):
            activity.append(
                ActivityItem(
                    id=f"project-{project.id}",
                    title="Project updated",
                    description=project.name,
                    timestamp=project.updated_at,
                    type="project",
                )
            )
        activity.sort(key=lambda item: item.timestamp, reverse=True)
        activity = activity[:8]

        return DashboardSummaryResponse(
            total_projects=self.projects.count_owned(owner.id),
            total_reviews=self.reviews.count_for_owner(owner.id),
            critical_issues=self.reviews.sum_critical_for_owner(owner.id),
            average_quality_score=self.reviews.average_quality_for_owner(owner.id),
            recent_projects=recent_projects,
            quality_trend=quality_trend,
            issue_distribution=issue_distribution,
            review_activity=review_activity,
            recent_reviews=recent_reviews,
            activity=activity,
        )
