"""Organization, team, invitation, and project-access API routes."""

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, Response, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.api.routes.auth import limiter
from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.models.user import User
from app.schemas.organization import (
    InvitationAcceptResponse,
    InvitationCreateRequest,
    InvitationResponse,
    MemberResponse,
    MemberRoleUpdateRequest,
    OrganizationCreateRequest,
    OrganizationDashboardResponse,
    OrganizationResponse,
    OrganizationUpdateRequest,
    OwnershipTransferRequest,
    PaginatedActivityResponse,
    PaginatedInvitationsResponse,
    PaginatedMembersResponse,
    PaginatedTeamsResponse,
    ProjectAccessResponse,
    ProjectAccessUpdateRequest,
    TeamCreateRequest,
    TeamMemberAddRequest,
    TeamMemberResponse,
    TeamResponse,
    TeamUpdateRequest,
)
from app.services.organization import OrganizationService

router = APIRouter(tags=["organizations"])


def get_organization_service(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> OrganizationService:
    return OrganizationService(
        db,
        frontend_base_url=settings.cors_origin_list[0]
        if settings.cors_origin_list
        else "http://localhost:3000",
    )


@router.post(
    "/organizations",
    response_model=OrganizationResponse,
    status_code=status.HTTP_201_CREATED,
)
@limiter.limit("10/minute")
def create_organization(
    request: Request,
    payload: OrganizationCreateRequest,
    current_user: User = Depends(get_current_user),
    service: OrganizationService = Depends(get_organization_service),
) -> OrganizationResponse:
    return service.create_organization(current_user, payload)


@router.get("/organizations", response_model=list[OrganizationResponse])
def list_organizations(
    current_user: User = Depends(get_current_user),
    service: OrganizationService = Depends(get_organization_service),
) -> list[OrganizationResponse]:
    return service.list_organizations(current_user)


@router.get("/organizations/{organization_id}", response_model=OrganizationResponse)
def get_organization(
    organization_id: UUID,
    current_user: User = Depends(get_current_user),
    service: OrganizationService = Depends(get_organization_service),
) -> OrganizationResponse:
    return service.get_organization(current_user, organization_id)


@router.patch("/organizations/{organization_id}", response_model=OrganizationResponse)
def update_organization(
    organization_id: UUID,
    payload: OrganizationUpdateRequest,
    current_user: User = Depends(get_current_user),
    service: OrganizationService = Depends(get_organization_service),
) -> OrganizationResponse:
    return service.update_organization(current_user, organization_id, payload)


@router.get(
    "/organizations/{organization_id}/dashboard",
    response_model=OrganizationDashboardResponse,
)
def organization_dashboard(
    organization_id: UUID,
    current_user: User = Depends(get_current_user),
    service: OrganizationService = Depends(get_organization_service),
) -> OrganizationDashboardResponse:
    return service.dashboard(current_user, organization_id)


@router.get(
    "/organizations/{organization_id}/members",
    response_model=PaginatedMembersResponse,
)
def list_members(
    organization_id: UUID,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    service: OrganizationService = Depends(get_organization_service),
) -> PaginatedMembersResponse:
    return service.list_members(
        current_user, organization_id, page=page, page_size=page_size
    )


@router.patch(
    "/organizations/{organization_id}/members/{user_id}",
    response_model=MemberResponse,
)
@limiter.limit("30/minute")
def update_member_role(
    request: Request,
    organization_id: UUID,
    user_id: UUID,
    payload: MemberRoleUpdateRequest,
    current_user: User = Depends(get_current_user),
    service: OrganizationService = Depends(get_organization_service),
) -> MemberResponse:
    return service.update_member_role(current_user, organization_id, user_id, payload)


@router.delete(
    "/organizations/{organization_id}/members/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def remove_member(
    organization_id: UUID,
    user_id: UUID,
    current_user: User = Depends(get_current_user),
    service: OrganizationService = Depends(get_organization_service),
) -> Response:
    service.remove_member(current_user, organization_id, user_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/organizations/{organization_id}/transfer-ownership",
    response_model=MemberResponse,
)
@limiter.limit("10/minute")
def transfer_ownership(
    request: Request,
    organization_id: UUID,
    payload: OwnershipTransferRequest,
    current_user: User = Depends(get_current_user),
    service: OrganizationService = Depends(get_organization_service),
) -> MemberResponse:
    return service.transfer_ownership(current_user, organization_id, payload)


@router.get(
    "/organizations/{organization_id}/teams",
    response_model=PaginatedTeamsResponse,
)
def list_teams(
    organization_id: UUID,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    service: OrganizationService = Depends(get_organization_service),
) -> PaginatedTeamsResponse:
    return service.list_teams(
        current_user, organization_id, page=page, page_size=page_size
    )


@router.post(
    "/organizations/{organization_id}/teams",
    response_model=TeamResponse,
    status_code=status.HTTP_201_CREATED,
)
@limiter.limit("20/minute")
def create_team(
    request: Request,
    organization_id: UUID,
    payload: TeamCreateRequest,
    current_user: User = Depends(get_current_user),
    service: OrganizationService = Depends(get_organization_service),
) -> TeamResponse:
    return service.create_team(current_user, organization_id, payload)


@router.patch(
    "/organizations/{organization_id}/teams/{team_id}",
    response_model=TeamResponse,
)
def update_team(
    organization_id: UUID,
    team_id: UUID,
    payload: TeamUpdateRequest,
    current_user: User = Depends(get_current_user),
    service: OrganizationService = Depends(get_organization_service),
) -> TeamResponse:
    return service.update_team(current_user, organization_id, team_id, payload)


@router.delete(
    "/organizations/{organization_id}/teams/{team_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_team(
    organization_id: UUID,
    team_id: UUID,
    current_user: User = Depends(get_current_user),
    service: OrganizationService = Depends(get_organization_service),
) -> Response:
    service.delete_team(current_user, organization_id, team_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/organizations/{organization_id}/teams/{team_id}/members",
    response_model=list[TeamMemberResponse],
)
def list_team_members(
    organization_id: UUID,
    team_id: UUID,
    current_user: User = Depends(get_current_user),
    service: OrganizationService = Depends(get_organization_service),
) -> list[TeamMemberResponse]:
    return service.list_team_members(current_user, organization_id, team_id)


@router.post(
    "/organizations/{organization_id}/teams/{team_id}/members",
    response_model=TeamMemberResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_team_member(
    organization_id: UUID,
    team_id: UUID,
    payload: TeamMemberAddRequest,
    current_user: User = Depends(get_current_user),
    service: OrganizationService = Depends(get_organization_service),
) -> TeamMemberResponse:
    return service.add_team_member(current_user, organization_id, team_id, payload)


@router.delete(
    "/organizations/{organization_id}/teams/{team_id}/members/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def remove_team_member(
    organization_id: UUID,
    team_id: UUID,
    user_id: UUID,
    current_user: User = Depends(get_current_user),
    service: OrganizationService = Depends(get_organization_service),
) -> Response:
    service.remove_team_member(current_user, organization_id, team_id, user_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/organizations/{organization_id}/invitations",
    response_model=InvitationResponse,
    status_code=status.HTTP_201_CREATED,
)
@limiter.limit("10/minute")
def create_invitation(
    request: Request,
    organization_id: UUID,
    payload: InvitationCreateRequest,
    current_user: User = Depends(get_current_user),
    service: OrganizationService = Depends(get_organization_service),
) -> InvitationResponse:
    return service.create_invitation(current_user, organization_id, payload)


@router.get(
    "/organizations/{organization_id}/invitations",
    response_model=PaginatedInvitationsResponse,
)
def list_invitations(
    organization_id: UUID,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    service: OrganizationService = Depends(get_organization_service),
) -> PaginatedInvitationsResponse:
    return service.list_invitations(
        current_user, organization_id, page=page, page_size=page_size
    )


@router.delete(
    "/organizations/{organization_id}/invitations/{invitation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def revoke_invitation(
    organization_id: UUID,
    invitation_id: UUID,
    current_user: User = Depends(get_current_user),
    service: OrganizationService = Depends(get_organization_service),
) -> Response:
    service.revoke_invitation(current_user, organization_id, invitation_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/invitations/{token}/accept",
    response_model=InvitationAcceptResponse,
)
@limiter.limit("20/minute")
def accept_invitation(
    request: Request,
    token: str,
    current_user: User = Depends(get_current_user),
    service: OrganizationService = Depends(get_organization_service),
) -> InvitationAcceptResponse:
    return service.accept_invitation(current_user, token)


@router.get(
    "/organizations/{organization_id}/activity",
    response_model=PaginatedActivityResponse,
)
def list_activity(
    organization_id: UUID,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    actor_id: UUID | None = None,
    action: str | None = None,
    start: datetime | None = None,
    end: datetime | None = None,
    current_user: User = Depends(get_current_user),
    service: OrganizationService = Depends(get_organization_service),
) -> PaginatedActivityResponse:
    return service.list_activity(
        current_user,
        organization_id,
        page=page,
        page_size=page_size,
        actor_id=actor_id,
        action=action,
        start=start,
        end=end,
    )


@router.get("/projects/{project_id}/access", response_model=ProjectAccessResponse)
def get_project_access(
    project_id: UUID,
    current_user: User = Depends(get_current_user),
    service: OrganizationService = Depends(get_organization_service),
) -> ProjectAccessResponse:
    return service.get_project_access(current_user, project_id)


@router.put("/projects/{project_id}/access", response_model=ProjectAccessResponse)
def update_project_access(
    project_id: UUID,
    payload: ProjectAccessUpdateRequest,
    current_user: User = Depends(get_current_user),
    service: OrganizationService = Depends(get_organization_service),
) -> ProjectAccessResponse:
    return service.update_project_access(current_user, project_id, payload)
