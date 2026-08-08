"""Project API routes."""

from uuid import UUID

from fastapi import APIRouter, Depends, File, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.core.config import get_settings
from app.core.exceptions import ValidationAppError
from app.db.session import get_db
from app.models.user import User
from app.schemas.project import (
    CreateDevReviewRequest,
    PaginatedActivityResponse,
    PaginatedFindingsResponse,
    PaginatedProjectsResponse,
    PaginatedReviewsResponse,
    ProjectCreateRequest,
    ProjectDeleteRequest,
    ProjectResponse,
    ProjectUpdateRequest,
    ReviewDetailResponse,
    StartReviewRequest,
    ZipUploadMetaResponse,
)
from app.services.project import ProjectService

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("", response_model=PaginatedProjectsResponse)
def list_projects(
    search: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    provider: str | None = Query(default=None),
    language: str | None = Query(default=None),
    sort_by: str = Query(default="updated_at"),
    sort_dir: str = Query(default="desc"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedProjectsResponse:
    return ProjectService(db).list_projects(
        current_user,
        search=search,
        status=status_filter,
        provider=provider,
        language=language,
        sort_by=sort_by,
        sort_dir=sort_dir,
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


@router.patch("/{project_id}", response_model=ProjectResponse)
def update_project(
    project_id: UUID,
    payload: ProjectUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProjectResponse:
    return ProjectService(db).update_project(current_user, project_id, payload)


@router.post("/{project_id}/archive", response_model=ProjectResponse)
def archive_project(
    project_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProjectResponse:
    return ProjectService(db).archive_project(current_user, project_id)


@router.post("/{project_id}/restore", response_model=ProjectResponse)
def restore_project(
    project_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProjectResponse:
    return ProjectService(db).restore_project(current_user, project_id)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project_id: UUID,
    payload: ProjectDeleteRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    ProjectService(db).delete_project(current_user, project_id, payload)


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


@router.get("/{project_id}/findings", response_model=PaginatedFindingsResponse)
def list_project_findings(
    project_id: UUID,
    severity: str | None = Query(default=None),
    category: str | None = Query(default=None),
    file_path: str | None = Query(default=None, alias="file"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedFindingsResponse:
    return ProjectService(db).list_project_findings(
        current_user,
        project_id,
        severity=severity,
        category=category,
        file_path=file_path,
        page=page,
        page_size=page_size,
    )


@router.get("/{project_id}/activity", response_model=PaginatedActivityResponse)
def list_project_activity(
    project_id: UUID,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedActivityResponse:
    return ProjectService(db).list_project_activity(
        current_user,
        project_id,
        page=page,
        page_size=page_size,
    )


@router.post(
    "/{project_id}/reviews/start",
    response_model=ReviewDetailResponse,
    status_code=status.HTTP_201_CREATED,
)
def start_review(
    project_id: UUID,
    payload: StartReviewRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReviewDetailResponse:
    """Queue/create a development review record. AI engine arrives in Phase 6."""
    return ProjectService(db).start_review(current_user, project_id, payload)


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
    """Backward-compatible development review helper."""
    return ProjectService(db).create_dev_review(current_user, project_id, payload)


@router.post(
    "/{project_id}/uploads/zip",
    response_model=ZipUploadMetaResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_project_zip(
    project_id: UUID,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ZipUploadMetaResponse:
    settings = get_settings()
    max_bytes = settings.max_zip_upload_mb * 1024 * 1024
    payload = await file.read()
    if len(payload) > max_bytes:
        raise ValidationAppError(
            f"Archive exceeds the {settings.max_zip_upload_mb} MB upload limit."
        )
    return ProjectService(db).store_zip_upload(
        current_user,
        project_id,
        filename=file.filename or "upload.zip",
        payload=payload,
    )
