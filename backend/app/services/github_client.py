"""Centralized GitHub REST API client."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from urllib.parse import quote

import httpx

from app.core.config import Settings, get_settings
from app.core.exceptions import AppError, NotFoundError, ValidationAppError
from app.core.logging import get_logger

logger = get_logger(__name__)


class GitHubAPIError(AppError):
    def __init__(self, message: str, *, code: str = "github_api_error", status_code: int = 400) -> None:
        super().__init__(message, code=code)
        self.status_code = status_code


class GitHubRateLimitError(GitHubAPIError):
    def __init__(self, message: str = "GitHub API rate limit exceeded. Try again later.") -> None:
        super().__init__(message, code="github_rate_limited", status_code=429)


@dataclass(frozen=True)
class GitHubUserInfo:
    id: str
    login: str
    avatar_url: str | None


@dataclass(frozen=True)
class GitHubRepoInfo:
    id: str
    full_name: str
    name: str
    owner: str
    private: bool
    html_url: str
    description: str | None
    default_branch: str
    language: str | None
    updated_at: str | None


@dataclass(frozen=True)
class GitHubBranchInfo:
    name: str
    commit_sha: str
    protected: bool = False


class GitHubClient:
    """Authenticated GitHub API helper. Never logs tokens or repository contents."""

    def __init__(
        self,
        access_token: str,
        *,
        settings: Settings | None = None,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        if not access_token:
            raise ValidationAppError("GitHub access token is missing.")
        self._token = access_token
        self.settings = settings or get_settings()
        self._transport = transport

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "CodeGuardian-AI",
        }

    def _client(self) -> httpx.Client:
        return httpx.Client(
            base_url=self.settings.github_api_base_url,
            headers=self._headers(),
            timeout=self.settings.github_api_timeout_seconds,
            transport=self._transport,
        )

    def _raise_for_status(self, response: httpx.Response) -> None:
        if response.status_code == 401:
            raise GitHubAPIError(
                "GitHub authorization expired or was revoked. Reconnect GitHub.",
                code="github_unauthorized",
                status_code=401,
            )
        if response.status_code == 403 and response.headers.get("X-RateLimit-Remaining") == "0":
            reset = response.headers.get("X-RateLimit-Reset")
            detail = "GitHub API rate limit exceeded."
            if reset:
                detail = f"{detail} Resets at epoch {reset}."
            raise GitHubRateLimitError(detail)
        if response.status_code == 403:
            raise GitHubAPIError(
                "GitHub denied this request. Check repository permissions.",
                code="github_forbidden",
                status_code=403,
            )
        if response.status_code == 404:
            raise NotFoundError("GitHub repository or resource was not found.")
        if response.status_code >= 400:
            logger.warning(
                "github_api_error status=%s path=%s",
                response.status_code,
                response.request.url.path if response.request else "unknown",
            )
            raise GitHubAPIError(
                "GitHub is temporarily unavailable. Please try again.",
                status_code=response.status_code,
            )

    def get_authenticated_user(self) -> GitHubUserInfo:
        with self._client() as client:
            response = client.get("/user")
            self._raise_for_status(response)
            data = response.json()
        return GitHubUserInfo(
            id=str(data["id"]),
            login=str(data["login"]),
            avatar_url=data.get("avatar_url"),
        )

    def list_repositories(
        self,
        *,
        page: int = 1,
        per_page: int = 30,
        search: str | None = None,
    ) -> tuple[list[GitHubRepoInfo], bool]:
        page = max(page, 1)
        per_page = min(max(per_page, 1), 100)
        params: dict[str, Any] = {
            "page": page,
            "per_page": per_page,
            "sort": "updated",
            "direction": "desc",
            "affiliation": "owner,collaborator,organization_member",
        }
        with self._client() as client:
            response = client.get("/user/repos", params=params)
            self._raise_for_status(response)
            payload = response.json()
        repos = [_parse_repo(item) for item in payload]
        if search:
            needle = search.strip().lower()
            repos = [
                repo
                for repo in repos
                if needle in repo.name.lower()
                or needle in repo.full_name.lower()
                or needle in (repo.description or "").lower()
            ]
        has_more = len(payload) >= per_page
        return repos, has_more

    def get_repository(self, owner: str, repo: str) -> GitHubRepoInfo:
        with self._client() as client:
            response = client.get(f"/repos/{quote(owner)}/{quote(repo)}")
            self._raise_for_status(response)
            return _parse_repo(response.json())

    def list_branches(
        self,
        owner: str,
        repo: str,
        *,
        page: int = 1,
        per_page: int = 100,
    ) -> tuple[list[GitHubBranchInfo], bool]:
        page = max(page, 1)
        per_page = min(max(per_page, 1), 100)
        with self._client() as client:
            response = client.get(
                f"/repos/{quote(owner)}/{quote(repo)}/branches",
                params={"page": page, "per_page": per_page},
            )
            self._raise_for_status(response)
            payload = response.json()
        branches = [
            GitHubBranchInfo(
                name=str(item["name"]),
                commit_sha=str(item["commit"]["sha"]),
                protected=bool(item.get("protected", False)),
            )
            for item in payload
        ]
        return branches, len(payload) >= per_page

    def get_branch(self, owner: str, repo: str, branch: str) -> GitHubBranchInfo:
        with self._client() as client:
            response = client.get(
                f"/repos/{quote(owner)}/{quote(repo)}/branches/{quote(branch, safe='')}"
            )
            self._raise_for_status(response)
            data = response.json()
        return GitHubBranchInfo(
            name=str(data["name"]),
            commit_sha=str(data["commit"]["sha"]),
            protected=bool(data.get("protected", False)),
        )

    def download_archive(self, owner: str, repo: str, ref: str) -> bytes:
        """Download a zipball for an exact ref (branch or commit SHA)."""
        max_bytes = self.settings.max_github_source_mb * 1024 * 1024
        path = f"/repos/{quote(owner)}/{quote(repo)}/zipball/{quote(ref, safe='')}"
        with self._client() as client:
            with client.stream("GET", path, follow_redirects=True) as response:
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
            raise ValidationAppError("GitHub returned an empty archive.")
        return payload

    def revoke_authorization(self) -> None:
        """Best-effort token revocation. Failures are ignored by callers."""
        client_id = self.settings.github_client_id
        client_secret = self.settings.github_client_secret
        if not client_id or not client_secret:
            return
        try:
            with httpx.Client(timeout=self.settings.github_api_timeout_seconds) as client:
                response = client.delete(
                    f"https://api.github.com/applications/{quote(client_id)}/token",
                    auth=(client_id, client_secret),
                    headers={
                        "Accept": "application/vnd.github+json",
                        "X-GitHub-Api-Version": "2022-11-28",
                        "User-Agent": "CodeGuardian-AI",
                    },
                    json={"access_token": self._token},
                )
                if response.status_code not in {204, 404}:
                    logger.warning(
                        "github_revoke_unexpected status=%s",
                        response.status_code,
                    )
        except Exception:
            logger.warning("github_revoke_failed")


def _parse_repo(data: dict[str, Any]) -> GitHubRepoInfo:
    owner = data.get("owner") or {}
    return GitHubRepoInfo(
        id=str(data["id"]),
        full_name=str(data["full_name"]),
        name=str(data["name"]),
        owner=str(owner.get("login") or data["full_name"].split("/")[0]),
        private=bool(data.get("private", False)),
        html_url=str(data.get("html_url") or ""),
        description=data.get("description"),
        default_branch=str(data.get("default_branch") or "main"),
        language=data.get("language"),
        updated_at=data.get("updated_at"),
    )
