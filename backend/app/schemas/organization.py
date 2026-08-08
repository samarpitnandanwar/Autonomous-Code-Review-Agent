"""Organization / team / invitation schemas."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.models.enums import OrganizationRole, ProjectRole, ProjectVisibility


def _slugify(value: str) -> str:
    import re

    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug[:100] or "org"


class OrganizationCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    slug: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=5000)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Name is required.")
        return cleaned

    @field_validator("slug")
    @classmethod
    def normalize_slug(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = _slugify(value.strip())
        if not cleaned:
            raise ValueError("Slug is required.")
        return cleaned


class OrganizationUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Name is required.")
        return cleaned


class OrganizationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    slug: str
    description: str | None
    role: OrganizationRole | None = None
    created_by: UUID | None
    archived_at: datetime | None
    created_at: datetime
    updated_at: datetime


class OrganizationStatsResponse(BaseModel):
    members: int
    teams: int
    projects: int
    reviews: int
    quality_score: float | None
    security_score: float | None
    critical_findings: int


class OrganizationDashboardResponse(BaseModel):
    organization: OrganizationResponse
    stats: OrganizationStatsResponse
    recent_activity: list["OrganizationActivityResponse"]


class MemberResponse(BaseModel):
    user_id: UUID
    email: str
    full_name: str
    role: OrganizationRole
    teams: list[str]
    joined_at: datetime
    status: str = "active"


class MemberRoleUpdateRequest(BaseModel):
    role: OrganizationRole


class OwnershipTransferRequest(BaseModel):
    new_owner_user_id: UUID


class TeamCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    slug: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=5000)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Name is required.")
        return cleaned

    @field_validator("slug")
    @classmethod
    def normalize_slug(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _slugify(value.strip())


class TeamUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Name is required.")
        return cleaned


class TeamMemberResponse(BaseModel):
    user_id: UUID
    email: str
    full_name: str
    joined_at: datetime


class TeamResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    name: str
    slug: str
    description: str | None
    member_count: int = 0
    project_count: int = 0
    created_at: datetime
    updated_at: datetime


class TeamMemberAddRequest(BaseModel):
    user_id: UUID


class InvitationCreateRequest(BaseModel):
    email: EmailStr
    role: OrganizationRole = OrganizationRole.MEMBER

    @field_validator("role")
    @classmethod
    def disallow_owner_invite(cls, value: OrganizationRole) -> OrganizationRole:
        if value == OrganizationRole.OWNER:
            raise ValueError("Cannot invite as OWNER. Transfer ownership instead.")
        return value


class InvitationResponse(BaseModel):
    id: UUID
    organization_id: UUID
    email: str
    role: OrganizationRole
    expires_at: datetime
    invited_by: UUID | None
    accepted_at: datetime | None
    revoked_at: datetime | None
    created_at: datetime
    # Returned only at creation time for local/dev accept flow.
    accept_token: str | None = None


class InvitationAcceptResponse(BaseModel):
    organization: OrganizationResponse
    membership: MemberResponse


class OrganizationActivityResponse(BaseModel):
    id: UUID
    organization_id: UUID
    actor_id: UUID | None
    actor_name: str | None = None
    action: str
    metadata: dict
    created_at: datetime


class PaginatedMembersResponse(BaseModel):
    items: list[MemberResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class PaginatedTeamsResponse(BaseModel):
    items: list[TeamResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class PaginatedInvitationsResponse(BaseModel):
    items: list[InvitationResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class PaginatedActivityResponse(BaseModel):
    items: list[OrganizationActivityResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class ProjectAccessTeamEntry(BaseModel):
    team_id: UUID
    team_name: str
    role: ProjectRole


class ProjectAccessMemberEntry(BaseModel):
    user_id: UUID
    email: str
    full_name: str
    role: ProjectRole


class ProjectAccessResponse(BaseModel):
    project_id: UUID
    organization_id: UUID
    visibility: ProjectVisibility
    teams: list[ProjectAccessTeamEntry]
    members: list[ProjectAccessMemberEntry]


class ProjectAccessUpdateRequest(BaseModel):
    visibility: ProjectVisibility | None = None
    teams: list[ProjectAccessTeamEntry] | None = None
    members: list[ProjectAccessMemberEntry] | None = None


class SessionInfoResponse(BaseModel):
    id: UUID
    user_agent: str | None
    ip_address: str | None
    created_at: datetime
    last_used_at: datetime | None
    is_current: bool = False
