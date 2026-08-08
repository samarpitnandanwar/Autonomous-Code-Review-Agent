"""Review API routes."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.project import (
    PaginatedReviewsResponse,
    ReviewDetailResponse,
    ReviewFileContentResponse,
    ReviewFileListResponse,
)
from app.services.project import ProjectService

router = APIRouter(prefix="/reviews", tags=["reviews"])


@router.get("/recent", response_model=PaginatedReviewsResponse)
def list_recent_reviews(
    project_id: UUID | None = Query(default=None),
    status: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedReviewsResponse:
    return ProjectService(db).list_reviews(
        current_user,
        project_id=project_id,
        status=status,
        page=page,
        page_size=page_size,
    )


@router.get("/{review_id}", response_model=ReviewDetailResponse)
def get_review(
    review_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReviewDetailResponse:
    return ProjectService(db).get_review(current_user, review_id)


@router.get("/{review_id}/files", response_model=ReviewFileListResponse)
def list_review_files(
    review_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReviewFileListResponse:
    return ProjectService(db).list_review_files(current_user, review_id)


@router.get("/{review_id}/files/{file_path:path}", response_model=ReviewFileContentResponse)
def get_review_file(
    review_id: UUID,
    file_path: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReviewFileContentResponse:
    return ProjectService(db).get_review_file(current_user, review_id, file_path)


@router.post("/{review_id}/cancel", response_model=ReviewDetailResponse)
def cancel_review(
    review_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReviewDetailResponse:
    return ProjectService(db).cancel_review(current_user, review_id)
