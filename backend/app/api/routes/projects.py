"""Project API routes."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.project import (
    CreateDevReviewRequest,
    PaginatedProjectsResponse,
    PaginatedReviewsResponse,
    ProjectCreateRequest,
    ProjectResponse,
    ReviewDetailResponse,
)
from app.services.project import ProjectService

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("", response_model=PaginatedProjectsResponse)
def list_projects(
    search: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedProjectsResponse:
    return ProjectService(db).list_projects(
        current_user,
        search=search,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProjectResponse:
    return ProjectService(db).create_project(current_user, payload)


@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(
    project_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProjectResponse:
    return ProjectService(db).get_project(current_user, project_id)


@router.get("/{project_id}/reviews", response_model=PaginatedReviewsResponse)
def list_project_reviews(
    project_id: UUID,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedReviewsResponse:
    return ProjectService(db).list_project_reviews(
        current_user,
        project_id,
        page=page,
        page_size=page_size,
    )


@router.post(
    "/{project_id}/reviews/dev",
    response_model=ReviewDetailResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_dev_review(
    project_id: UUID,
    payload: CreateDevReviewRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReviewDetailResponse:
    """Development-only helper to create a sample completed review (no AI)."""
    return ProjectService(db).create_dev_review(current_user, project_id, payload)
