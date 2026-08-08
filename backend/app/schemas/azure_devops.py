"""Azure DevOps integration Pydantic schemas."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class AzureDevOpsConnectionResponse(BaseModel):
    connected: bool
    configured: bool = False
    display_name: str | None = None
    email: str | None = None
    organization: str | None = None
    organization_id: str | None = None
    scopes: str | None = None
    connected_at: datetime | None = None
    last_used_at: datetime | None = None


class AzureDevOpsAuthorizeResponse(BaseModel):
    authorize_url: str


class AzureOrganization(BaseModel):
    account_id: str
    account_name: str
    account_uri: str | None = None


class AzureOrganizationListResponse(BaseModel):
    items: list[AzureOrganization]


class AzureProject(BaseModel):
    id: str
    name: str
    description: str | None = None
    visibility: str | None = None
    last_update_time: str | None = None
    url: str | None = None


class AzureProjectListResponse(BaseModel):
    items: list[AzureProject]
    top: int
    skip: int
    has_more: bool


class AzureRepository(BaseModel):
    id: str
    name: str
    url: str | None = None
    web_url: str | None = None
    default_branch: str
    project_id: str
    project_name: str
    size: int | None = None


class AzureRepositoryListResponse(BaseModel):
    items: list[AzureRepository]


class AzureBranch(BaseModel):
    name: str
    commit_sha: str
    is_default: bool = False


class AzureBranchListResponse(BaseModel):
    items: list[AzureBranch]


class CreateAzureDevOpsProjectRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    organization: str = Field(min_length=1, max_length=200)
    azure_project: str = Field(min_length=1, max_length=200)
    repository_id: str = Field(min_length=1, max_length=128)
    default_branch: str | None = Field(default=None, min_length=1, max_length=200)
    primary_language: str | None = Field(default=None, max_length=100)

    @field_validator("name", "organization", "azure_project", "repository_id")
    @classmethod
    def strip_required(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("This field is required.")
        return cleaned

    @field_validator("default_branch")
    @classmethod
    def strip_branch(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class ExistingAzureProjectHint(BaseModel):
    id: UUID
    name: str
