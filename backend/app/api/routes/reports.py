"""Reports and analytics API routes."""

from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.core.exceptions import ValidationAppError
from app.db.session import get_db
from app.models.user import User
from app.schemas.analytics import (
    FindingTrendPoint,
    NamedCount,
    ProjectComparisonItem,
    QualityTrendPoint,
    ReportSummary,
    ReportsOverviewResponse,
    ReviewActivityPoint,
    ScoreBreakdown,
    SecurityAnalytics,
)
from app.services.analytics import AnalyticsService, resolve_date_range
from app.services.report_export import ReportService

router = APIRouter(prefix="/reports", tags=["reports"])


def _parse_filters(
    *,
    range: str,
    project_id: UUID | None,
    start: date | None,
    end: date | None,
) -> tuple[str, UUID | None, date | None, date | None]:
    return range, project_id, start, end


@router.get("/overview", response_model=ReportsOverviewResponse)
def reports_overview(
    range: str = Query(default="30d", alias="range"),
    project_id: UUID | None = Query(default=None),
    start: date | None = Query(default=None),
    end: date | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReportsOverviewResponse:
    range_key, project_id, start, end = _parse_filters(
        range=range, project_id=project_id, start=start, end=end
    )
    return AnalyticsService(db).overview(
        current_user,
        range_key=range_key,
        project_id=project_id,
        start=start,
        end=end,
    )


@router.get("/summary", response_model=ReportSummary)
def report_summary(
    range: str = Query(default="30d", alias="range"),
    project_id: UUID | None = Query(default=None),
    start: date | None = Query(default=None),
    end: date | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReportSummary:
    start_dt, end_dt, start_day, end_day = resolve_date_range(
        range_key=range, start=start, end=end
    )
    AnalyticsService(db)._owned_project(current_user, project_id)
    return AnalyticsService(db).summary(
        current_user,
        start_dt=start_dt,
        end_dt=end_dt,
        start_day=start_day,
        end_day=end_day,
        project_id=project_id,
    )


@router.get("/quality-trend", response_model=list[QualityTrendPoint])
def quality_trend(
    range: str = Query(default="30d", alias="range"),
    project_id: UUID | None = Query(default=None),
    start: date | None = Query(default=None),
    end: date | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[QualityTrendPoint]:
    start_dt, end_dt, _, _ = resolve_date_range(range_key=range, start=start, end=end)
    service = AnalyticsService(db)
    service._owned_project(current_user, project_id)
    return service.quality_trend(
        current_user, start_dt=start_dt, end_dt=end_dt, project_id=project_id
    )


@router.get("/review-activity", response_model=list[ReviewActivityPoint])
def review_activity(
    range: str = Query(default="30d", alias="range"),
    project_id: UUID | None = Query(default=None),
    start: date | None = Query(default=None),
    end: date | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ReviewActivityPoint]:
    start_dt, end_dt, _, _ = resolve_date_range(range_key=range, start=start, end=end)
    service = AnalyticsService(db)
    service._owned_project(current_user, project_id)
    return service.review_activity(
        current_user, start_dt=start_dt, end_dt=end_dt, project_id=project_id
    )


@router.get("/finding-trend", response_model=list[FindingTrendPoint])
def finding_trend(
    range: str = Query(default="30d", alias="range"),
    project_id: UUID | None = Query(default=None),
    start: date | None = Query(default=None),
    end: date | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[FindingTrendPoint]:
    start_dt, end_dt, _, _ = resolve_date_range(range_key=range, start=start, end=end)
    service = AnalyticsService(db)
    service._owned_project(current_user, project_id)
    return service.finding_trend(
        current_user, start_dt=start_dt, end_dt=end_dt, project_id=project_id
    )


@router.get("/severity-distribution", response_model=list[NamedCount])
def severity_distribution(
    range: str = Query(default="30d", alias="range"),
    project_id: UUID | None = Query(default=None),
    start: date | None = Query(default=None),
    end: date | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[NamedCount]:
    start_dt, end_dt, _, _ = resolve_date_range(range_key=range, start=start, end=end)
    service = AnalyticsService(db)
    service._owned_project(current_user, project_id)
    return service.severity_distribution(
        current_user, start_dt=start_dt, end_dt=end_dt, project_id=project_id
    )


@router.get("/category-distribution", response_model=list[NamedCount])
def category_distribution(
    range: str = Query(default="30d", alias="range"),
    project_id: UUID | None = Query(default=None),
    start: date | None = Query(default=None),
    end: date | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[NamedCount]:
    start_dt, end_dt, _, _ = resolve_date_range(range_key=range, start=start, end=end)
    service = AnalyticsService(db)
    service._owned_project(current_user, project_id)
    return service.category_distribution(
        current_user, start_dt=start_dt, end_dt=end_dt, project_id=project_id
    )


@router.get("/project-comparison", response_model=list[ProjectComparisonItem])
def project_comparison(
    range: str = Query(default="30d", alias="range"),
    project_id: UUID | None = Query(default=None),
    start: date | None = Query(default=None),
    end: date | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ProjectComparisonItem]:
    start_dt, end_dt, _, _ = resolve_date_range(range_key=range, start=start, end=end)
    service = AnalyticsService(db)
    service._owned_project(current_user, project_id)
    return service.project_comparison(
        current_user, start_dt=start_dt, end_dt=end_dt, project_id=project_id
    )


@router.get("/score-breakdown", response_model=ScoreBreakdown)
def score_breakdown(
    range: str = Query(default="30d", alias="range"),
    project_id: UUID | None = Query(default=None),
    start: date | None = Query(default=None),
    end: date | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ScoreBreakdown:
    start_dt, end_dt, _, _ = resolve_date_range(range_key=range, start=start, end=end)
    service = AnalyticsService(db)
    service._owned_project(current_user, project_id)
    return service.score_breakdown(
        current_user, start_dt=start_dt, end_dt=end_dt, project_id=project_id
    )


@router.get("/security", response_model=SecurityAnalytics)
def security_analytics(
    range: str = Query(default="30d", alias="range"),
    project_id: UUID | None = Query(default=None),
    start: date | None = Query(default=None),
    end: date | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SecurityAnalytics:
    start_dt, end_dt, _, _ = resolve_date_range(range_key=range, start=start, end=end)
    service = AnalyticsService(db)
    service._owned_project(current_user, project_id)
    return service.security_analytics(
        current_user, start_dt=start_dt, end_dt=end_dt, project_id=project_id
    )


@router.get("/export.csv")
def export_csv(
    dataset: str = Query(default="project_summary"),
    range: str = Query(default="30d", alias="range"),
    project_id: UUID | None = Query(default=None),
    start: date | None = Query(default=None),
    end: date | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    if dataset not in {"project_summary", "review_summary", "finding_summary"}:
        raise ValidationAppError("Unsupported export dataset.")
    overview = AnalyticsService(db).overview(
        current_user,
        range_key=range,
        project_id=project_id,
        start=start,
        end=end,
    )
    filename, content = ReportService().generate_csv(overview, dataset=dataset)
    return Response(
        content=content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
