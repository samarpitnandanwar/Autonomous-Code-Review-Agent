"""GitHub integration Pydantic schemas."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class GitHubConnectionResponse(BaseModel):
    connected: bool
    github_username: str | None = None
    github_user_id: str | None = None
    github_avatar_url: str | None = None
    scopes: str | None = None
    connected_at: datetime | None = None
    last_used_at: datetime | None = None
    configured: bool = False


class GitHubAuthorizeResponse(BaseModel):
    authorize_url: str


class GitHubRepository(BaseModel):
    id: str
    full_name: str
    name: str
    owner: str
    private: bool
    html_url: str
    description: str | None = None
    default_branch: str
    language: str | None = None
    updated_at: str | None = None
    visibility: str


class GitHubRepositoryListResponse(BaseModel):
    items: list[GitHubRepository]
    page: int
    per_page: int
    has_more: bool


class GitHubBranch(BaseModel):
    name: str
    commit_sha: str
    protected: bool = False


class GitHubBranchListResponse(BaseModel):
    items: list[GitHubBranch]
    page: int
    per_page: int
    has_more: bool


class CreateGitHubProjectRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    owner: str = Field(min_length=1, max_length=200)
    repo: str = Field(min_length=1, max_length=200)
    default_branch: str | None = Field(default=None, min_length=1, max_length=200)
    primary_language: str | None = Field(default=None, max_length=100)

    @field_validator("name", "owner", "repo")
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


class GitHubProjectConfig(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    github_owner: str | None = None
    github_repo: str | None = None
    github_repo_id: str | None = None
    default_branch: str
    repository_url: str | None = None
    last_analyzed_commit: str | None = None


class ExistingProjectHint(BaseModel):
    id: UUID
    name: str
