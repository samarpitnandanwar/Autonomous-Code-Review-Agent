"""Azure DevOps integration API routes."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.azure_devops import (
    AzureBranchListResponse,
    AzureDevOpsAuthorizeResponse,
    AzureDevOpsConnectionResponse,
    AzureOrganizationListResponse,
    AzureProjectListResponse,
    AzureRepositoryListResponse,
    CreateAzureDevOpsProjectRequest,
)
from app.schemas.project import ProjectResponse
from app.services.azure_devops_service import AzureDevOpsService

router = APIRouter(prefix="/azure-devops", tags=["azure-devops"])


def get_azure_service(db: Session = Depends(get_db)) -> AzureDevOpsService:
    return AzureDevOpsService(db)


@router.get("/connection", response_model=AzureDevOpsConnectionResponse)
def get_connection(
    current_user: User = Depends(get_current_user),
    service: AzureDevOpsService = Depends(get_azure_service),
) -> AzureDevOpsConnectionResponse:
    return service.connection_status(current_user)


@router.get("/connect", response_model=AzureDevOpsAuthorizeResponse)
def connect_azure(
    current_user: User = Depends(get_current_user),
    service: AzureDevOpsService = Depends(get_azure_service),
) -> AzureDevOpsAuthorizeResponse:
    return service.begin_connect(current_user)


@router.get("/callback")
def azure_callback(
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
    service: AzureDevOpsService = Depends(get_azure_service),
) -> RedirectResponse:
    redirect_to = service.complete_oauth(code=code, state=state, error=error)
    return RedirectResponse(url=redirect_to, status_code=302)


@router.delete("/connection", response_model=AzureDevOpsConnectionResponse)
def disconnect_azure(
    current_user: User = Depends(get_current_user),
    service: AzureDevOpsService = Depends(get_azure_service),
) -> AzureDevOpsConnectionResponse:
    return service.disconnect(current_user)


@router.get("/organizations", response_model=AzureOrganizationListResponse)
def list_organizations(
    current_user: User = Depends(get_current_user),
    service: AzureDevOpsService = Depends(get_azure_service),
) -> AzureOrganizationListResponse:
    return service.list_organizations(current_user)


@router.get(
    "/organizations/{organization}/projects",
    response_model=AzureProjectListResponse,
)
def list_projects(
    organization: str,
    top: int = Query(default=50, ge=1, le=100),
    skip: int = Query(default=0, ge=0),
    search: str | None = Query(default=None, max_length=200),
    current_user: User = Depends(get_current_user),
    service: AzureDevOpsService = Depends(get_azure_service),
) -> AzureProjectListResponse:
    return service.list_projects(
        current_user, organization, top=top, skip=skip, search=search
    )


@router.get(
    "/organizations/{organization}/projects/{project}/repositories",
    response_model=AzureRepositoryListResponse,
)
def list_repositories(
    organization: str,
    project: str,
    search: str | None = Query(default=None, max_length=200),
    current_user: User = Depends(get_current_user),
    service: AzureDevOpsService = Depends(get_azure_service),
) -> AzureRepositoryListResponse:
    return service.list_repositories(
        current_user, organization, project, search=search
    )


@router.get(
    "/organizations/{organization}/projects/{project}/repositories/{repository_id}/branches",
    response_model=AzureBranchListResponse,
)
def list_branches(
    organization: str,
    project: str,
    repository_id: str,
    current_user: User = Depends(get_current_user),
    service: AzureDevOpsService = Depends(get_azure_service),
) -> AzureBranchListResponse:
    return service.list_branches(
        current_user, organization, project, repository_id
    )


@router.post("/projects", response_model=ProjectResponse, status_code=201)
def create_azure_project(
    payload: CreateAzureDevOpsProjectRequest,
    current_user: User = Depends(get_current_user),
    service: AzureDevOpsService = Depends(get_azure_service),
) -> ProjectResponse:
    return service.create_project_from_azure(current_user, payload)


@router.post("/projects/{project_id}/refresh", response_model=ProjectResponse)
def refresh_azure_project(
    project_id: UUID,
    current_user: User = Depends(get_current_user),
    service: AzureDevOpsService = Depends(get_azure_service),
) -> ProjectResponse:
    return service.refresh_repository(current_user, project_id)
