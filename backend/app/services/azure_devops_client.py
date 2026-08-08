"""Centralized Azure DevOps REST API client."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from urllib.parse import quote

import httpx

from app.core.config import Settings, get_settings
from app.core.exceptions import AppError, NotFoundError, ValidationAppError
from app.core.logging import get_logger

logger = get_logger(__name__)

API_VERSION = "7.1"


class AzureDevOpsAPIError(AppError):
    def __init__(
        self,
        message: str,
        *,
        code: str = "azure_devops_api_error",
        status_code: int = 400,
    ) -> None:
        super().__init__(message, code=code)
        self.status_code = status_code


class AzureDevOpsRateLimitError(AzureDevOpsAPIError):
    def __init__(
        self,
        message: str = "Azure DevOps API rate limit exceeded. Try again later.",
    ) -> None:
        super().__init__(message, code="azure_devops_rate_limited", status_code=429)


@dataclass(frozen=True)
class AzureProfile:
    id: str
    display_name: str
    email: str | None


@dataclass(frozen=True)
class AzureOrganization:
    account_id: str
    account_name: str
    account_uri: str | None = None


@dataclass(frozen=True)
class AzureProjectInfo:
    id: str
    name: str
    description: str | None
    visibility: str | None
    last_update_time: str | None
    url: str | None = None


@dataclass(frozen=True)
class AzureRepositoryInfo:
    id: str
    name: str
    url: str | None
    web_url: str | None
    default_branch: str
    project_id: str
    project_name: str
    size: int | None = None


@dataclass(frozen=True)
class AzureBranchInfo:
    name: str
    commit_sha: str
    is_default: bool = False


class AzureDevOpsClient:
    """Authenticated Azure DevOps API helper. Never logs tokens or source contents."""

    def __init__(
        self,
        access_token: str,
        *,
        settings: Settings | None = None,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        if not access_token:
            raise ValidationAppError("Azure DevOps access token is missing.")
        self._token = access_token
        self.settings = settings or get_settings()
        self._transport = transport

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._token}",
            "Accept": "application/json",
            "User-Agent": "CodeGuardian-AI",
        }

    def _client(self, base_url: str) -> httpx.Client:
        return httpx.Client(
            base_url=base_url,
            headers=self._headers(),
            timeout=self.settings.azure_devops_api_timeout_seconds,
            transport=self._transport,
        )

    def _raise_for_status(self, response: httpx.Response) -> None:
        if response.status_code == 401:
            raise AzureDevOpsAPIError(
                "Azure DevOps authorization expired or was revoked. Reconnect Azure DevOps.",
                code="azure_devops_unauthorized",
                status_code=401,
            )
        if response.status_code == 403:
            raise AzureDevOpsAPIError(
                "Azure DevOps denied this request. Check organization permissions.",
                code="azure_devops_forbidden",
                status_code=403,
            )
        if response.status_code == 404:
            raise NotFoundError("Azure DevOps resource was not found.")
        if response.status_code == 429:
            raise AzureDevOpsRateLimitError()
        if response.status_code >= 400:
            logger.warning(
                "azure_devops_api_error status=%s path=%s",
                response.status_code,
                response.request.url.path if response.request else "unknown",
            )
            raise AzureDevOpsAPIError(
                "Azure DevOps is temporarily unavailable. Please try again.",
                status_code=response.status_code,
            )

    def get_profile(self) -> AzureProfile:
        with self._client(self.settings.azure_devops_vssps_base_url) as client:
            response = client.get(
                "/_apis/profile/profiles/me",
                params={"api-version": API_VERSION},
            )
            self._raise_for_status(response)
            data = response.json()
        return AzureProfile(
            id=str(data.get("id") or data.get("publicAlias") or ""),
            display_name=str(data.get("displayName") or data.get("coreAttributes", {}).get("DisplayName", {}).get("value") or "Azure DevOps User"),
            email=(
                data.get("emailAddress")
                or data.get("coreAttributes", {}).get("EmailAddress", {}).get("value")
            ),
        )

    def list_organizations(self, member_id: str) -> list[AzureOrganization]:
        with self._client(self.settings.azure_devops_vssps_base_url) as client:
            response = client.get(
                "/_apis/accounts",
                params={"memberId": member_id, "api-version": API_VERSION},
            )
            self._raise_for_status(response)
            payload = response.json()
        values = payload.get("value", payload if isinstance(payload, list) else [])
        orgs: list[AzureOrganization] = []
        for item in values:
            orgs.append(
                AzureOrganization(
                    account_id=str(item.get("accountId") or item.get("id") or ""),
                    account_name=str(item.get("accountName") or item.get("name") or ""),
                    account_uri=item.get("accountUri"),
                )
            )
        return [org for org in orgs if org.account_name]

    def list_projects(
        self,
        organization: str,
        *,
        top: int = 50,
        skip: int = 0,
        search: str | None = None,
    ) -> tuple[list[AzureProjectInfo], bool]:
        top = min(max(top, 1), 100)
        skip = max(skip, 0)
        with self._client(self.settings.azure_devops_api_base_url) as client:
            response = client.get(
                f"/{quote(organization)}/_apis/projects",
                params={
                    "api-version": API_VERSION,
                    "$top": top,
                    "$skip": skip,
                    "stateFilter": "WellFormed",
                },
            )
            self._raise_for_status(response)
            payload = response.json()
        values = payload.get("value", [])
        projects = [
            AzureProjectInfo(
                id=str(item["id"]),
                name=str(item["name"]),
                description=item.get("description"),
                visibility=item.get("visibility"),
                last_update_time=item.get("lastUpdateTime"),
                url=item.get("url"),
            )
            for item in values
        ]
        if search:
            needle = search.strip().lower()
            projects = [
                project
                for project in projects
                if needle in project.name.lower()
                or needle in (project.description or "").lower()
            ]
        has_more = len(values) >= top
        return projects, has_more

    def list_repositories(
        self,
        organization: str,
        project: str,
        *,
        search: str | None = None,
    ) -> list[AzureRepositoryInfo]:
        with self._client(self.settings.azure_devops_api_base_url) as client:
            response = client.get(
                f"/{quote(organization)}/{quote(project)}/_apis/git/repositories",
                params={"api-version": API_VERSION},
            )
            self._raise_for_status(response)
            payload = response.json()
        values = payload.get("value", [])
        repos = [_parse_repo(item) for item in values]
        if search:
            needle = search.strip().lower()
            repos = [repo for repo in repos if needle in repo.name.lower()]
        return repos

    def get_repository(
        self,
        organization: str,
        project: str,
        repository_id: str,
    ) -> AzureRepositoryInfo:
        with self._client(self.settings.azure_devops_api_base_url) as client:
            response = client.get(
                f"/{quote(organization)}/{quote(project)}/_apis/git/repositories/{quote(repository_id)}",
                params={"api-version": API_VERSION},
            )
            self._raise_for_status(response)
            return _parse_repo(response.json())

    def list_branches(
        self,
        organization: str,
        project: str,
        repository_id: str,
        *,
        default_branch: str | None = None,
    ) -> list[AzureBranchInfo]:
        with self._client(self.settings.azure_devops_api_base_url) as client:
            response = client.get(
                f"/{quote(organization)}/{quote(project)}/_apis/git/repositories/{quote(repository_id)}/refs",
                params={
                    "api-version": API_VERSION,
                    "filter": "heads/",
                },
            )
            self._raise_for_status(response)
            payload = response.json()
        values = payload.get("value", [])
        branches: list[AzureBranchInfo] = []
        default_name = (default_branch or "").removeprefix("refs/heads/")
        for item in values:
            ref_name = str(item.get("name") or "")
            if not ref_name.startswith("refs/heads/"):
                continue
            short = ref_name.removeprefix("refs/heads/")
            branches.append(
                AzureBranchInfo(
                    name=short,
                    commit_sha=str(item.get("objectId") or ""),
                    is_default=short == default_name,
                )
            )
        return branches

    def get_branch(
        self,
        organization: str,
        project: str,
        repository_id: str,
        branch: str,
    ) -> AzureBranchInfo:
        branches = self.list_branches(organization, project, repository_id)
        for item in branches:
            if item.name == branch:
                return item
        raise NotFoundError(f"Branch “{branch}” was not found.")

    def download_archive(
        self,
        organization: str,
        project: str,
        repository_id: str,
        *,
        commit_sha: str,
    ) -> bytes:
        max_mb = (
            self.settings.max_azure_devops_source_mb
            or self.settings.max_provider_source_mb
            or self.settings.max_github_source_mb
        )
        max_bytes = max_mb * 1024 * 1024
        path = (
            f"/{quote(organization)}/{quote(project)}/_apis/git/repositories/"
            f"{quote(repository_id)}/items"
        )
        params = {
            "path": "/",
            "versionDescriptor.version": commit_sha,
            "versionDescriptor.versionType": "commit",
            "recursionLevel": "Full",
            "$format": "zip",
            "api-version": API_VERSION,
        }
        with self._client(self.settings.azure_devops_api_base_url) as client:
            with client.stream("GET", path, params=params, follow_redirects=True) as response:
                self._raise_for_status(response)
                chunks: list[bytes] = []
                total = 0
                for chunk in response.iter_bytes():
                    total += len(chunk)
                    if total > max_bytes:
                        raise ValidationAppError(
                            "This repository exceeds the current review limits."
                        )
                    chunks.append(chunk)
        payload = b"".join(chunks)
        if not payload:
            raise ValidationAppError("Azure DevOps returned an empty archive.")
        return payload


def _parse_repo(data: dict[str, Any]) -> AzureRepositoryInfo:
    project = data.get("project") or {}
    default_branch = str(data.get("defaultBranch") or "refs/heads/main")
    short_default = default_branch.removeprefix("refs/heads/") or "main"
    return AzureRepositoryInfo(
        id=str(data["id"]),
        name=str(data["name"]),
        url=data.get("remoteUrl") or data.get("url"),
        web_url=data.get("webUrl"),
        default_branch=short_default,
        project_id=str(project.get("id") or ""),
        project_name=str(project.get("name") or ""),
        size=data.get("size"),
    )
