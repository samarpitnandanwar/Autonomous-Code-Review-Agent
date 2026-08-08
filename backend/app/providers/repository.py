"""Repository provider abstractions for future GitHub/Azure/upload integrations."""

from __future__ import annotations

import abc
from dataclasses import dataclass

from app.core.exceptions import ValidationAppError
from app.models.enums import RepositoryProvider


@dataclass(frozen=True)
class RepositoryRef:
    provider: RepositoryProvider
    url: str | None
    default_branch: str


class BaseRepositoryProvider(abc.ABC):
    """Future-facing interface. Phase 5 only validates and describes capability."""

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
    provider = RepositoryProvider.GITHUB

    def validate_ref(self, ref: RepositoryRef) -> None:
        # OAuth / API cloning arrives in later phases.
        return None

    def connection_status(self) -> str:
        return "Coming soon — connect later"


class AzureDevOpsRepositoryProvider(BaseRepositoryProvider):
    provider = RepositoryProvider.AZURE_DEVOPS

    def validate_ref(self, ref: RepositoryRef) -> None:
        return None

    def connection_status(self) -> str:
        return "Coming soon — connect later"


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
