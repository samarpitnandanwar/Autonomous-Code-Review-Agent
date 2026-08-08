"""GitHub integration API routes."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.github import (
    CreateGitHubProjectRequest,
    GitHubAuthorizeResponse,
    GitHubBranchListResponse,
    GitHubConnectionResponse,
    GitHubRepository,
    GitHubRepositoryListResponse,
)
from app.schemas.project import ProjectResponse
from app.services.github_service import GitHubService

router = APIRouter(prefix="/github", tags=["github"])


def get_github_service(db: Session = Depends(get_db)) -> GitHubService:
    return GitHubService(db)


@router.get("/connection", response_model=GitHubConnectionResponse)
def get_connection(
    current_user: User = Depends(get_current_user),
    service: GitHubService = Depends(get_github_service),
) -> GitHubConnectionResponse:
    return service.connection_status(current_user)


@router.get("/connect", response_model=GitHubAuthorizeResponse)
def connect_github(
    current_user: User = Depends(get_current_user),
    service: GitHubService = Depends(get_github_service),
) -> GitHubAuthorizeResponse:
    return service.begin_connect(current_user)


@router.get("/callback")
def github_callback(
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
    service: GitHubService = Depends(get_github_service),
) -> RedirectResponse:
    """OAuth callback — validates state, stores encrypted token, redirects to frontend."""
    redirect_to = service.complete_oauth(code=code, state=state, error=error)
    return RedirectResponse(url=redirect_to, status_code=302)


@router.delete("/connection", response_model=GitHubConnectionResponse)
def disconnect_github(
    current_user: User = Depends(get_current_user),
    service: GitHubService = Depends(get_github_service),
) -> GitHubConnectionResponse:
    return service.disconnect(current_user)


@router.get("/repositories", response_model=GitHubRepositoryListResponse)
def list_repositories(
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=30, ge=1, le=100),
    search: str | None = Query(default=None, max_length=200),
    current_user: User = Depends(get_current_user),
    service: GitHubService = Depends(get_github_service),
) -> GitHubRepositoryListResponse:
    return service.list_repositories(
        current_user, page=page, per_page=per_page, search=search
    )


@router.get("/repositories/{owner}/{repo}", response_model=GitHubRepository)
def get_repository(
    owner: str,
    repo: str,
    current_user: User = Depends(get_current_user),
    service: GitHubService = Depends(get_github_service),
) -> GitHubRepository:
    return service.get_repository(current_user, owner, repo)


@router.get(
    "/repositories/{owner}/{repo}/branches",
    response_model=GitHubBranchListResponse,
)
def list_branches(
    owner: str,
    repo: str,
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=100, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    service: GitHubService = Depends(get_github_service),
) -> GitHubBranchListResponse:
    return service.list_branches(
        current_user, owner, repo, page=page, per_page=per_page
    )


@router.post("/projects", response_model=ProjectResponse, status_code=201)
def create_github_project(
    payload: CreateGitHubProjectRequest,
    current_user: User = Depends(get_current_user),
    service: GitHubService = Depends(get_github_service),
) -> ProjectResponse:
    return service.create_project_from_github(current_user, payload)


@router.post(
    "/projects/{project_id}/refresh",
    response_model=ProjectResponse,
)
def refresh_github_project(
    project_id: UUID,
    current_user: User = Depends(get_current_user),
    service: GitHubService = Depends(get_github_service),
) -> ProjectResponse:
    return service.refresh_repository(current_user, project_id)
