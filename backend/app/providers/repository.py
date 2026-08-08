"""Repository provider abstractions for GitHub/Azure/upload integrations."""

from __future__ import annotations

import abc
import re
from dataclasses import dataclass

from app.core.exceptions import ValidationAppError
from app.models.enums import RepositoryProvider

_GITHUB_URL_RE = re.compile(
    r"^(https://github\.com/|github\.com/)(?P<owner>[A-Za-z0-9_.-]+)/(?P<repo>[A-Za-z0-9_.-]+?)(?:\.git)?/?$",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class RepositoryRef:
    provider: RepositoryProvider
    url: str | None
    default_branch: str


class BaseRepositoryProvider(abc.ABC):
    """Provider interface used for validation and connection status labels."""

    provider: RepositoryProvider

    @abc.abstractmethod
    def validate_ref(self, ref: RepositoryRef) -> None:
        raise NotImplementedError

    @abc.abstractmethod
    def connection_status(self) -> str:
        """Human-readable connection readiness for UI."""
        raise NotImplementedError


class NoneRepositoryProvider(BaseRepositoryProvider):
    provider = RepositoryProvider.NONE

    def validate_ref(self, ref: RepositoryRef) -> None:
        return None

    def connection_status(self) -> str:
        return "No source connected"


class GitHubRepositoryProvider(BaseRepositoryProvider):
    """GitHub provider — OAuth + API source download (Phase 10)."""

    provider = RepositoryProvider.GITHUB

    def validate_ref(self, ref: RepositoryRef) -> None:
        if not ref.url:
            # Projects created via GitHub picker store metadata separately.
            return None
        cleaned = ref.url.strip()
        if not _GITHUB_URL_RE.match(cleaned):
            raise ValidationAppError(
                "GitHub repository URL must look like https://github.com/owner/repo."
            )
        return None

    def connection_status(self) -> str:
        return "Connect GitHub to select a repository"

    def parse_owner_repo(self, url: str) -> tuple[str, str]:
        match = _GITHUB_URL_RE.match(url.strip())
        if not match:
            raise ValidationAppError("Invalid GitHub repository URL.")
        return match.group("owner"), match.group("repo")


class AzureDevOpsRepositoryProvider(BaseRepositoryProvider):
    """Azure DevOps provider — Entra ID OAuth + REST source download (Phase 11)."""

    provider = RepositoryProvider.AZURE_DEVOPS

    def validate_ref(self, ref: RepositoryRef) -> None:
        if not ref.url:
            return None
        cleaned = ref.url.strip().lower()
        if "dev.azure.com/" not in cleaned and "visualstudio.com/" not in cleaned:
            raise ValidationAppError(
                "Azure DevOps repository URL must use dev.azure.com or visualstudio.com."
            )
        return None

    def connection_status(self) -> str:
        return "Connect Azure DevOps to select a repository"


class UploadRepositoryProvider(BaseRepositoryProvider):
    provider = RepositoryProvider.UPLOAD

    def validate_ref(self, ref: RepositoryRef) -> None:
        return None

    def connection_status(self) -> str:
        return "ZIP upload foundation available"


def get_repository_provider(provider: RepositoryProvider | str) -> BaseRepositoryProvider:
    value = RepositoryProvider(provider) if isinstance(provider, str) else provider
    mapping: dict[RepositoryProvider, BaseRepositoryProvider] = {
        RepositoryProvider.NONE: NoneRepositoryProvider(),
        RepositoryProvider.GITHUB: GitHubRepositoryProvider(),
        RepositoryProvider.AZURE_DEVOPS: AzureDevOpsRepositoryProvider(),
        RepositoryProvider.UPLOAD: UploadRepositoryProvider(),
    }
    try:
        return mapping[value]
    except KeyError as exc:
        raise ValidationAppError("Unsupported repository provider.") from exc
