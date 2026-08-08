"""Analytics aggregation service for reports."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from uuid import UUID

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import NotFoundError, ValidationAppError
from app.models.enums import FindingSeverity, ProjectHealthStatus, ReviewStatus
from app.models.project import Project
from app.models.review import Review
from app.models.review_finding import ReviewFinding
from app.models.user import User
from app.repositories.project import ProjectRepository
from app.services.authorization import AuthorizationService
from app.schemas.analytics import (
    FindingTrendPoint,
    HealthTrendPoint,
    NamedCount,
    ProjectComparisonItem,
    QualityTrendPoint,
    RecentReviewItem,
    ReportSummary,
    ReportsOverviewResponse,
    ReviewActivityPoint,
    ScoreBreakdown,
    SecurityAnalytics,
    SourceContribution,
)
from app.services.project import compute_project_health

SEVERITY_COLORS = {
    "CRITICAL": "#EF4444",
    "HIGH": "#F97316",
    "MEDIUM": "#F59E0B",
    "LOW": "#3B82F6",
    "INFO": "#94A3B8",
}

CATEGORY_COLORS = {
    "Security": "#EF4444",
    "Bug": "#F59E0B",
    "Bugs": "#F59E0B",
    "Performance": "#3B82F6",
    "Architecture": "#A78BFA",
    "Quality": "#22C55E",
    "Code Quality": "#22C55E",
    "Documentation": "#94A3B8",
    "Testing": "#14B8A6",
}

RANGE_DAYS = {
    "7d": 7,
    "30d": 30,
    "90d": 90,
    "6m": 182,
    "12m": 365,
}

COMPLETED_STATUSES = (ReviewStatus.COMPLETED.value, ReviewStatus.PARTIAL.value)


def resolve_date_range(
    *,
    range_key: str = "30d",
    start: date | None = None,
    end: date | None = None,
) -> tuple[datetime, datetime, date, date]:
    now = datetime.now(UTC)
    end_dt = now.replace(hour=23, minute=59, second=59, microsecond=999999)
    if range_key == "custom":
        if start is None or end is None:
            raise ValidationAppError("Custom range requires start and end dates.")
        if start > end:
            raise ValidationAppError("Start date must be on or before end date.")
        if (end - start).days > 730:
            raise ValidationAppError("Date range cannot exceed 730 days.")
        start_dt = datetime(start.year, start.month, start.day, tzinfo=UTC)
        end_dt = datetime(end.year, end.month, end.day, 23, 59, 59, 999999, tzinfo=UTC)
        return start_dt, end_dt, start, end

    if range_key not in RANGE_DAYS:
        raise ValidationAppError("Invalid date range.")
    days = RANGE_DAYS[range_key]
    start_day = (now - timedelta(days=days - 1)).date()
    start_dt = datetime(start_day.year, start_day.month, start_day.day, tzinfo=UTC)
    return start_dt, end_dt, start_day, end_dt.date()


class AnalyticsService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.projects = ProjectRepository(db)
        self.authz = AuthorizationService(db)

    def _owned_project(self, owner: User, project_id: UUID | None) -> Project | None:
        if project_id is None:
            return None
        project = self.projects.get_owned(project_id, owner.id)
        if project is None:
            raise NotFoundError("Project not found.")
        return project

    def _base_review_filters(
        self,
        owner_id: UUID,
        *,
        start: datetime,
        end: datetime,
        project_id: UUID | None,
        completed_only: bool = False,
        use_created: bool = False,
    ) -> list:
        stamp = Review.created_at if use_created else Review.completed_at
        filters = [
            self.authz.accessible_project_filter(owner_id),
            stamp.is_not(None),
            stamp >= start,
            stamp <= end,
        ]
        if project_id is not None:
            filters.append(Review.project_id == project_id)
        if completed_only:
            filters.append(Review.status.in_(list(COMPLETED_STATUSES)))
        return filters

    def overview(
        self,
        owner: User,
        *,
        range_key: str = "30d",
        project_id: UUID | None = None,
        start: date | None = None,
        end: date | None = None,
    ) -> ReportsOverviewResponse:
        self._owned_project(owner, project_id)
        start_dt, end_dt, start_day, end_day = resolve_date_range(
            range_key=range_key,
            start=start,
            end=end,
        )
        summary = self.summary(
            owner,
            start_dt=start_dt,
            end_dt=end_dt,
            start_day=start_day,
            end_day=end_day,
            project_id=project_id,
        )
        return ReportsOverviewResponse(
            summary=summary,
            quality_trend=self.quality_trend(
                owner, start_dt=start_dt, end_dt=end_dt, project_id=project_id
            ),
            review_activity=self.review_activity(
                owner, start_dt=start_dt, end_dt=end_dt, project_id=project_id
            ),
            finding_trend=self.finding_trend(
                owner, start_dt=start_dt, end_dt=end_dt, project_id=project_id
            ),
            severity_distribution=self.severity_distribution(
                owner, start_dt=start_dt, end_dt=end_dt, project_id=project_id
            ),
            category_distribution=self.category_distribution(
                owner, start_dt=start_dt, end_dt=end_dt, project_id=project_id
            ),
            score_breakdown=self.score_breakdown(
                owner, start_dt=start_dt, end_dt=end_dt, project_id=project_id
            ),
            security=self.security_analytics(
                owner, start_dt=start_dt, end_dt=end_dt, project_id=project_id
            ),
            source_contribution=self.source_contribution(
                owner, start_dt=start_dt, end_dt=end_dt, project_id=project_id
            ),
            project_comparison=self.project_comparison(
                owner, start_dt=start_dt, end_dt=end_dt, project_id=project_id
            ),
            health_trend=self.health_trend(
                owner, start_dt=start_dt, end_dt=end_dt, project_id=project_id
            ),
            recent_reviews=self.recent_reviews(
                owner, start_dt=start_dt, end_dt=end_dt, project_id=project_id
            ),
        )

    def summary(
        self,
        owner: User,
        *,
        start_dt: datetime,
        end_dt: datetime,
        start_day: date,
        end_day: date,
        project_id: UUID | None,
    ) -> ReportSummary:
        completed_filters = self._base_review_filters(
            owner.id,
            start=start_dt,
            end=end_dt,
            project_id=project_id,
            completed_only=True,
        )
        started_filters = self._base_review_filters(
            owner.id,
            start=start_dt,
            end=end_dt,
            project_id=project_id,
            use_created=True,
        )

        completed = self.db.scalar(
            select(func.count(Review.id))
            .join(Project, Project.id == Review.project_id)
            .where(*completed_filters)
        ) or 0
        failed = self.db.scalar(
            select(func.count(Review.id))
            .join(Project, Project.id == Review.project_id)
            .where(
                *started_filters,
                Review.status == ReviewStatus.FAILED.value,
            )
        ) or 0
        started = self.db.scalar(
            select(func.count(Review.id))
            .join(Project, Project.id == Review.project_id)
            .where(*started_filters)
        ) or 0

        avg_quality = self.db.scalar(
            select(func.avg(Review.quality_score))
            .join(Project, Project.id == Review.project_id)
            .where(*completed_filters, Review.quality_score.is_not(None))
        )
        avg_security = self.db.scalar(
            select(func.avg(Review.security_score))
            .join(Project, Project.id == Review.project_id)
            .where(*completed_filters, Review.security_score.is_not(None))
        )

        severity_sums = self.db.execute(
            select(
                func.coalesce(func.sum(Review.critical_count), 0),
                func.coalesce(func.sum(Review.high_count), 0),
                func.coalesce(func.sum(Review.medium_count), 0),
                func.coalesce(func.sum(Review.low_count), 0),
                func.coalesce(func.sum(Review.info_count), 0),
            )
            .join(Project, Project.id == Review.project_id)
            .where(*completed_filters)
        ).one()

        duration = self.db.scalar(
            select(
                func.avg(
                    func.extract("epoch", Review.completed_at - Review.started_at)
                )
            )
            .join(Project, Project.id == Review.project_id)
            .where(
                *completed_filters,
                Review.started_at.is_not(None),
                Review.completed_at.is_not(None),
            )
        )

        project_filters = [self.authz.accessible_project_filter(owner.id)]
        if project_id is not None:
            project_filters.append(Project.id == project_id)
        projects_count = self.db.scalar(
            select(func.count(Project.id)).where(*project_filters)
        ) or 0

        return ReportSummary(
            overall_quality_score=round(float(avg_quality), 2) if avg_quality is not None else None,
            reviews_completed=int(completed),
            reviews_failed=int(failed),
            reviews_started=int(started),
            critical_findings=int(severity_sums[0]),
            high_findings=int(severity_sums[1]),
            medium_findings=int(severity_sums[2]),
            low_findings=int(severity_sums[3]),
            info_findings=int(severity_sums[4]),
            security_score=round(float(avg_security), 2) if avg_security is not None else None,
            average_review_duration_seconds=round(float(duration), 1) if duration is not None else None,
            projects_count=int(projects_count),
            has_data=int(completed) > 0 or int(started) > 0,
            start_date=start_day,
            end_date=end_day,
            project_id=project_id,
        )

    def quality_trend(
        self,
        owner: User,
        *,
        start_dt: datetime,
        end_dt: datetime,
        project_id: UUID | None,
    ) -> list[QualityTrendPoint]:
        filters = self._base_review_filters(
            owner.id,
            start=start_dt,
            end=end_dt,
            project_id=project_id,
            completed_only=True,
        )
        stmt = (
            select(
                func.date_trunc("day", Review.completed_at).label("day"),
                func.avg(Review.quality_score),
            )
            .join(Project, Project.id == Review.project_id)
            .where(*filters, Review.quality_score.is_not(None))
            .group_by("day")
            .order_by("day")
        )
        return [
            QualityTrendPoint(date=_day_key(row[0]), score=round(float(row[1]), 2))
            for row in self.db.execute(stmt).all()
            if row[0] is not None and row[1] is not None
        ]

    def review_activity(
        self,
        owner: User,
        *,
        start_dt: datetime,
        end_dt: datetime,
        project_id: UUID | None,
    ) -> list[ReviewActivityPoint]:
        filters = [
            self.authz.accessible_project_filter(owner.id),
            Review.created_at >= start_dt,
            Review.created_at <= end_dt,
        ]
        if project_id is not None:
            filters.append(Review.project_id == project_id)

        stmt = (
            select(
                func.date_trunc("day", Review.created_at).label("day"),
                func.count(Review.id),
                func.sum(
                    case(
                        (
                            Review.status.in_(list(COMPLETED_STATUSES)),
                            1,
                        ),
                        else_=0,
                    )
                ),
                func.sum(
                    case((Review.status == ReviewStatus.FAILED.value, 1), else_=0)
                ),
            )
            .join(Project, Project.id == Review.project_id)
            .where(*filters)
            .group_by("day")
            .order_by("day")
        )
        return [
            ReviewActivityPoint(
                date=_day_key(row[0]),
                started=int(row[1] or 0),
                completed=int(row[2] or 0),
                failed=int(row[3] or 0),
            )
            for row in self.db.execute(stmt).all()
            if row[0] is not None
        ]

    def finding_trend(
        self,
        owner: User,
        *,
        start_dt: datetime,
        end_dt: datetime,
        project_id: UUID | None,
    ) -> list[FindingTrendPoint]:
        filters = self._base_review_filters(
            owner.id,
            start=start_dt,
            end=end_dt,
            project_id=project_id,
            completed_only=True,
        )
        stmt = (
            select(
                func.date_trunc("day", Review.completed_at).label("day"),
                func.coalesce(func.sum(Review.critical_count), 0),
                func.coalesce(func.sum(Review.high_count), 0),
                func.coalesce(func.sum(Review.medium_count), 0),
                func.coalesce(func.sum(Review.low_count), 0),
                func.coalesce(func.sum(Review.info_count), 0),
            )
            .join(Project, Project.id == Review.project_id)
            .where(*filters)
            .group_by("day")
            .order_by("day")
        )
        return [
            FindingTrendPoint(
                date=_day_key(row[0]),
                critical=int(row[1] or 0),
                high=int(row[2] or 0),
                medium=int(row[3] or 0),
                low=int(row[4] or 0),
                info=int(row[5] or 0),
            )
            for row in self.db.execute(stmt).all()
            if row[0] is not None
        ]

    def severity_distribution(
        self,
        owner: User,
        *,
        start_dt: datetime,
        end_dt: datetime,
        project_id: UUID | None,
    ) -> list[NamedCount]:
        filters = self._base_review_filters(
            owner.id,
            start=start_dt,
            end=end_dt,
            project_id=project_id,
            completed_only=True,
        )
        stmt = (
            select(
                func.coalesce(func.sum(Review.critical_count), 0),
                func.coalesce(func.sum(Review.high_count), 0),
                func.coalesce(func.sum(Review.medium_count), 0),
                func.coalesce(func.sum(Review.low_count), 0),
                func.coalesce(func.sum(Review.info_count), 0),
            )
            .join(Project, Project.id == Review.project_id)
            .where(*filters)
        )
        row = self.db.execute(stmt).one()
        labels = [
            ("CRITICAL", int(row[0] or 0)),
            ("HIGH", int(row[1] or 0)),
            ("MEDIUM", int(row[2] or 0)),
            ("LOW", int(row[3] or 0)),
            ("INFO", int(row[4] or 0)),
        ]
        return [
            NamedCount(name=name, value=value, color=SEVERITY_COLORS[name])
            for name, value in labels
            if value > 0
        ]

    def category_distribution(
        self,
        owner: User,
        *,
        start_dt: datetime,
        end_dt: datetime,
        project_id: UUID | None,
    ) -> list[NamedCount]:
        filters = [
            self.authz.accessible_project_filter(owner.id),
            Review.status.in_(list(COMPLETED_STATUSES)),
            Review.completed_at.is_not(None),
            Review.completed_at >= start_dt,
            Review.completed_at <= end_dt,
        ]
        if project_id is not None:
            filters.append(Review.project_id == project_id)
        stmt = (
            select(ReviewFinding.category, func.count(ReviewFinding.id))
            .join(Review, Review.id == ReviewFinding.review_id)
            .join(Project, Project.id == Review.project_id)
            .where(*filters)
            .group_by(ReviewFinding.category)
            .order_by(func.count(ReviewFinding.id).desc())
        )
        return [
            NamedCount(
                name=str(row[0]),
                value=int(row[1]),
                color=CATEGORY_COLORS.get(str(row[0]), "#60A5FA"),
            )
            for row in self.db.execute(stmt).all()
        ]

    def score_breakdown(
        self,
        owner: User,
        *,
        start_dt: datetime,
        end_dt: datetime,
        project_id: UUID | None,
    ) -> ScoreBreakdown:
        filters = self._base_review_filters(
            owner.id,
            start=start_dt,
            end=end_dt,
            project_id=project_id,
            completed_only=True,
        )
        stmt = (
            select(
                func.avg(Review.quality_score),
                func.avg(Review.security_score),
                func.avg(Review.reliability_score),
                func.avg(Review.performance_score),
                func.avg(Review.architecture_score),
                func.avg(Review.maintainability_score),
                func.avg(Review.testing_score),
            )
            .join(Project, Project.id == Review.project_id)
            .where(*filters)
        )
        row = self.db.execute(stmt).one()

        def _avg(value: object) -> float | None:
            return round(float(value), 2) if value is not None else None

        return ScoreBreakdown(
            overall=_avg(row[0]),
            security=_avg(row[1]),
            reliability=_avg(row[2]),
            performance=_avg(row[3]),
            architecture=_avg(row[4]),
            maintainability=_avg(row[5]),
            testing=_avg(row[6]),
        )

    def security_analytics(
        self,
        owner: User,
        *,
        start_dt: datetime,
        end_dt: datetime,
        project_id: UUID | None,
    ) -> SecurityAnalytics:
        filters = [
            self.authz.accessible_project_filter(owner.id),
            Review.status.in_(list(COMPLETED_STATUSES)),
            Review.completed_at.is_not(None),
            Review.completed_at >= start_dt,
            Review.completed_at <= end_dt,
            ReviewFinding.category.ilike("%security%"),
        ]
        if project_id is not None:
            filters.append(Review.project_id == project_id)

        critical = self.db.scalar(
            select(func.count(ReviewFinding.id))
            .join(Review, Review.id == ReviewFinding.review_id)
            .join(Project, Project.id == Review.project_id)
            .where(*filters, ReviewFinding.severity == FindingSeverity.CRITICAL.value)
        ) or 0
        high = self.db.scalar(
            select(func.count(ReviewFinding.id))
            .join(Review, Review.id == ReviewFinding.review_id)
            .join(Project, Project.id == Review.project_id)
            .where(*filters, ReviewFinding.severity == FindingSeverity.HIGH.value)
        ) or 0
        total = self.db.scalar(
            select(func.count(ReviewFinding.id))
            .join(Review, Review.id == ReviewFinding.review_id)
            .join(Project, Project.id == Review.project_id)
            .where(*filters)
        ) or 0

        avg_security = self.db.scalar(
            select(func.avg(Review.security_score))
            .join(Project, Project.id == Review.project_id)
            .where(
                *self._base_review_filters(
                    owner.id,
                    start=start_dt,
                    end=end_dt,
                    project_id=project_id,
                    completed_only=True,
                ),
                Review.security_score.is_not(None),
            )
        )

        trend_stmt = (
            select(
                func.date_trunc("day", Review.completed_at).label("day"),
                func.count(ReviewFinding.id),
            )
            .join(Review, Review.id == ReviewFinding.review_id)
            .join(Project, Project.id == Review.project_id)
            .where(*filters)
            .group_by("day")
            .order_by("day")
        )
        trend = [
            FindingTrendPoint(
                date=_day_key(row[0]),
                critical=int(row[1] or 0),
            )
            for row in self.db.execute(trend_stmt).all()
            if row[0] is not None
        ]

        return SecurityAnalytics(
            security_score=round(float(avg_security), 2) if avg_security is not None else None,
            critical_security_findings=int(critical),
            high_security_findings=int(high),
            security_findings_total=int(total),
            trend=trend,
        )

    def source_contribution(
        self,
        owner: User,
        *,
        start_dt: datetime,
        end_dt: datetime,
        project_id: UUID | None,
    ) -> SourceContribution:
        filters = [
            self.authz.accessible_project_filter(owner.id),
            Review.status.in_(list(COMPLETED_STATUSES)),
            Review.completed_at.is_not(None),
            Review.completed_at >= start_dt,
            Review.completed_at <= end_dt,
        ]
        if project_id is not None:
            filters.append(Review.project_id == project_id)

        static_count = self.db.scalar(
            select(func.count(ReviewFinding.id))
            .join(Review, Review.id == ReviewFinding.review_id)
            .join(Project, Project.id == Review.project_id)
            .where(*filters, ReviewFinding.source == "STATIC_ANALYZER")
        ) or 0
        ai_count = self.db.scalar(
            select(func.count(ReviewFinding.id))
            .join(Review, Review.id == ReviewFinding.review_id)
            .join(Project, Project.id == Review.project_id)
            .where(*filters, ReviewFinding.source == "AI_AGENT")
        ) or 0
        ai_unavailable = self.db.scalar(
            select(func.count(Review.id))
            .join(Project, Project.id == Review.project_id)
            .where(
                *self._base_review_filters(
                    owner.id,
                    start=start_dt,
                    end=end_dt,
                    project_id=project_id,
                    completed_only=True,
                ),
                Review.ai_analysis_available.is_(False),
            )
        ) or 0
        return SourceContribution(
            static_analyzer=int(static_count),
            ai_agent=int(ai_count),
            ai_unavailable_reviews=int(ai_unavailable),
        )

    def project_comparison(
        self,
        owner: User,
        *,
        start_dt: datetime,
        end_dt: datetime,
        project_id: UUID | None,
    ) -> list[ProjectComparisonItem]:
        stmt = (
            select(Project)
            .where(self.authz.accessible_project_filter(owner.id))
            .options(selectinload(Project.reviews).selectinload(Review.findings))
            .order_by(Project.name.asc())
        )
        if project_id is not None:
            stmt = stmt.where(Project.id == project_id)
        projects = list(self.db.scalars(stmt).unique().all())
        items: list[ProjectComparisonItem] = []
        for project in projects:
            scoped = [
                review
                for review in project.reviews
                if review.completed_at
                and start_dt <= review.completed_at <= end_dt
                and review.status in COMPLETED_STATUSES
            ]
            if not scoped and project_id is None:
                # Still show projects with any history in comparison, using latest completed.
                scoped = [
                    review
                    for review in project.reviews
                    if review.status in COMPLETED_STATUSES and review.quality_score is not None
                ][:1]
            latest = scoped[0] if scoped else None
            if latest is None and project.reviews:
                candidates = [
                    r
                    for r in project.reviews
                    if r.status in COMPLETED_STATUSES
                ]
                latest = candidates[0] if candidates else None

            reviews_count = len(
                [
                    r
                    for r in project.reviews
                    if r.created_at and start_dt <= r.created_at <= end_dt
                ]
            )
            critical = sum(r.critical_count for r in scoped) if scoped else (
                latest.critical_count if latest else 0
            )
            high = sum(r.high_count for r in scoped) if scoped else (
                latest.high_count if latest else 0
            )
            quality_values = [r.quality_score for r in scoped if r.quality_score is not None]
            security_values = [r.security_score for r in scoped if r.security_score is not None]
            health = compute_project_health(project)
            items.append(
                ProjectComparisonItem(
                    project_id=project.id,
                    project_name=project.name,
                    quality_score=(
                        round(sum(quality_values) / len(quality_values), 2)
                        if quality_values
                        else (latest.quality_score if latest else None)
                    ),
                    security_score=(
                        round(sum(security_values) / len(security_values), 2)
                        if security_values
                        else (latest.security_score if latest else None)
                    ),
                    reviews_count=reviews_count,
                    critical_count=int(critical),
                    high_count=int(high),
                    last_review_at=project.last_review_at,
                    health=health.value if isinstance(health, ProjectHealthStatus) else str(health),
                )
            )
        return items

    def health_trend(
        self,
        owner: User,
        *,
        start_dt: datetime,
        end_dt: datetime,
        project_id: UUID | None,
    ) -> list[HealthTrendPoint]:
        quality = self.quality_trend(
            owner, start_dt=start_dt, end_dt=end_dt, project_id=project_id
        )
        findings = {
            item.date: item.critical
            for item in self.finding_trend(
                owner, start_dt=start_dt, end_dt=end_dt, project_id=project_id
            )
        }
        points: list[HealthTrendPoint] = []
        for item in quality:
            critical = findings.get(item.date, 0)
            if critical > 0 or (item.score is not None and item.score < 6):
                health = "critical"
            elif item.score is not None and item.score < 8:
                health = "warning"
            elif item.score is None:
                health = "no_data"
            else:
                health = "healthy"
            points.append(
                HealthTrendPoint(
                    date=item.date,
                    health=health,  # type: ignore[arg-type]
                    quality_score=item.score,
                    critical_count=critical,
                )
            )
        return points

    def recent_reviews(
        self,
        owner: User,
        *,
        start_dt: datetime,
        end_dt: datetime,
        project_id: UUID | None,
        limit: int = 10,
    ) -> list[RecentReviewItem]:
        filters = [
            self.authz.accessible_project_filter(owner.id),
            Review.created_at >= start_dt,
            Review.created_at <= end_dt,
        ]
        if project_id is not None:
            filters.append(Review.project_id == project_id)
        stmt = (
            select(Review)
            .join(Project, Project.id == Review.project_id)
            .where(*filters)
            .options(selectinload(Review.project))
            .order_by(Review.created_at.desc())
            .limit(limit)
        )
        reviews = list(self.db.scalars(stmt).unique().all())
        return [
            RecentReviewItem(
                id=review.id,
                project_id=review.project_id,
                project_name=review.project.name if review.project else "Unknown",
                status=review.status,
                branch=review.branch,
                quality_score=review.quality_score,
                critical_count=review.critical_count,
                high_count=review.high_count,
                findings_count=review.findings_count,
                ai_analysis_available=bool(review.ai_analysis_available),
                completed_at=review.completed_at,
                created_at=review.created_at,
            )
            for review in reviews
        ]


def _day_key(value: object) -> str:
    if hasattr(value, "date"):
        return value.date().isoformat()  # type: ignore[no-any-return]
    return str(value)[:10]
