"""Dashboard API routes."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.project import ActivityItem, DashboardSummaryResponse
from app.services.project import ProjectService

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=DashboardSummaryResponse)
def dashboard_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DashboardSummaryResponse:
    return ProjectService(db).dashboard_summary(current_user)


@router.get("/activity", response_model=list[ActivityItem])
def dashboard_activity(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ActivityItem]:
    return ProjectService(db).dashboard_summary(current_user).activity
