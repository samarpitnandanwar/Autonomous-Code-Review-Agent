"""Azure DevOps integration service — ownership-scoped OAuth + repository ops."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from io import BytesIO
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError, ValidationAppError
from app.core.token_crypto import decrypt_secret, encrypt_secret
from app.models.azure_devops_connection import AzureDevOpsConnection
from app.models.enums import (
    DEFAULT_REVIEW_CATEGORIES,
    ProjectActivityAction,
    ProjectLifecycleStatus,
    ProjectVisibility,
    RepositoryProvider,
)
from app.models.project import Project
from app.models.user import User
from app.repositories.activity import ProjectActivityRepository
from app.repositories.project import ProjectRepository
from app.schemas.azure_devops import (
    AzureBranch,
    AzureBranchListResponse,
    AzureDevOpsAuthorizeResponse,
    AzureDevOpsConnectionResponse,
    AzureOrganization,
    AzureOrganizationListResponse,
    AzureProject,
    AzureProjectListResponse,
    AzureRepository,
    AzureRepositoryListResponse,
    CreateAzureDevOpsProjectRequest,
    ExistingAzureProjectHint,
)
from app.schemas.project import ProjectResponse
from app.services.organization import OrganizationService
from app.services.azure_devops_client import AzureDevOpsClient, AzureRepositoryInfo
from app.services.azure_devops_oauth import (
    build_authorize_url,
    create_oauth_state,
    exchange_code_for_token,
    frontend_redirect,
    parse_oauth_state,
    refresh_access_token,
)
from app.services.project import serialize_project
from app.services.zip_validation import validate_zip_upload
from app.storage import get_storage_backend


def _to_repo_schema(repo: AzureRepositoryInfo) -> AzureRepository:
    return AzureRepository(
        id=repo.id,
        name=repo.name,
        url=repo.url,
        web_url=repo.web_url,
        default_branch=repo.default_branch,
        project_id=repo.project_id,
        project_name=repo.project_name,
        size=repo.size,
    )


class AzureDevOpsService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.projects = ProjectRepository(db)
        self.activities = ProjectActivityRepository(db)

    def connection_status(self, user: User) -> AzureDevOpsConnectionResponse:
        from app.core.config import get_settings

        settings = get_settings()
        configured = bool(
            settings.azure_devops_client_id and settings.azure_devops_client_secret
        )
        connection = self._get_connection(user.id)
        if connection is None:
            return AzureDevOpsConnectionResponse(connected=False, configured=configured)
        return AzureDevOpsConnectionResponse(
            connected=True,
            configured=configured,
            display_name=connection.display_name,
            email=connection.email,
            organization=connection.organization,
            organization_id=connection.organization_id,
            scopes=connection.scopes,
            connected_at=connection.created_at,
            last_used_at=connection.last_used_at,
        )

    def begin_connect(self, user: User) -> AzureDevOpsAuthorizeResponse:
        state = create_oauth_state(user.id)
        return AzureDevOpsAuthorizeResponse(authorize_url=build_authorize_url(state))

    def complete_oauth(
        self,
        *,
        code: str | None,
        state: str | None,
        error: str | None,
    ) -> str:
        if error:
            return frontend_redirect("/integrations", azure="denied")
        if not code or not state:
            return frontend_redirect("/integrations", azure="error")
        try:
            user_id = parse_oauth_state(state)
        except Exception:
            return frontend_redirect("/integrations", azure="invalid_state")

        user = self.db.get(User, user_id)
        if user is None or not user.is_active:
            return frontend_redirect("/integrations", azure="error")

        try:
            token_payload = exchange_code_for_token(code)
            access_token = str(token_payload["access_token"])
            refresh_token = token_payload.get("refresh_token")
            expires_in = int(token_payload.get("expires_in") or 3600)
            scopes = str(token_payload.get("scope") or "")
            client = AzureDevOpsClient(access_token)
            profile = client.get_profile()
            orgs = client.list_organizations(profile.id) if profile.id else []
        except Exception:
            return frontend_redirect("/integrations", azure="error")

        preferred = orgs[0] if orgs else None
        now = datetime.now(UTC)
        existing = self._get_connection(user.id)
        encrypted = encrypt_secret(access_token)
        refresh_encrypted = (
            encrypt_secret(str(refresh_token)) if refresh_token else None
        )
        if existing is None:
            existing = AzureDevOpsConnection(
                user_id=user.id,
                ado_subject_id=profile.id or "unknown",
                display_name=profile.display_name,
                email=profile.email,
                organization=preferred.account_name if preferred else None,
                organization_id=preferred.account_id if preferred else None,
                access_token_encrypted=encrypted,
                refresh_token_encrypted=refresh_encrypted,
                token_expires_at=now + timedelta(seconds=expires_in),
                scopes=scopes,
                last_used_at=now,
            )
            self.db.add(existing)
        else:
            existing.ado_subject_id = profile.id or existing.ado_subject_id
            existing.display_name = profile.display_name
            existing.email = profile.email
            if preferred is not None:
                existing.organization = preferred.account_name
                existing.organization_id = preferred.account_id
            existing.access_token_encrypted = encrypted
            if refresh_encrypted:
                existing.refresh_token_encrypted = refresh_encrypted
            existing.token_expires_at = now + timedelta(seconds=expires_in)
            existing.scopes = scopes
            existing.last_used_at = now
            self.db.add(existing)
        self.db.commit()
        return frontend_redirect(
            "/integrations",
            azure="connected",
            name=profile.display_name,
        )

    def disconnect(self, user: User) -> AzureDevOpsConnectionResponse:
        connection = self._get_connection(user.id)
        if connection is None:
            return self.connection_status(user)
        self.db.delete(connection)
        self.db.commit()
        return self.connection_status(user)

    def list_organizations(self, user: User) -> AzureOrganizationListResponse:
        client, connection = self._client_for(user)
        orgs = client.list_organizations(connection.ado_subject_id)
        return AzureOrganizationListResponse(
            items=[
                AzureOrganization(
                    account_id=item.account_id,
                    account_name=item.account_name,
                    account_uri=item.account_uri,
                )
                for item in orgs
            ]
        )

    def list_projects(
        self,
        user: User,
        organization: str,
        *,
        top: int = 50,
        skip: int = 0,
        search: str | None = None,
    ) -> AzureProjectListResponse:
        client, connection = self._client_for(user)
        projects, has_more = client.list_projects(
            organization, top=top, skip=skip, search=search
        )
        connection.organization = organization
        self.db.add(connection)
        self.db.commit()
        return AzureProjectListResponse(
            items=[
                AzureProject(
                    id=item.id,
                    name=item.name,
                    description=item.description,
                    visibility=item.visibility,
                    last_update_time=item.last_update_time,
                    url=item.url,
                )
                for item in projects
            ],
            top=top,
            skip=skip,
            has_more=has_more,
        )

    def list_repositories(
        self,
        user: User,
        organization: str,
        project: str,
        *,
        search: str | None = None,
    ) -> AzureRepositoryListResponse:
        client, _ = self._client_for(user)
        repos = client.list_repositories(organization, project, search=search)
        return AzureRepositoryListResponse(items=[_to_repo_schema(repo) for repo in repos])

    def list_branches(
        self,
        user: User,
        organization: str,
        project: str,
        repository_id: str,
    ) -> AzureBranchListResponse:
        client, _ = self._client_for(user)
        repo = client.get_repository(organization, project, repository_id)
        branches = client.list_branches(
            organization,
            project,
            repository_id,
            default_branch=repo.default_branch,
        )
        return AzureBranchListResponse(
            items=[
                AzureBranch(
                    name=item.name,
                    commit_sha=item.commit_sha,
                    is_default=item.is_default,
                )
                for item in branches
            ]
        )

    def find_existing_project(
        self, user: User, repository_id: str
    ) -> ExistingAzureProjectHint | None:
        project = self.db.scalar(
            select(Project).where(
                Project.owner_id == user.id,
                Project.azure_repository_id == repository_id,
                Project.status != ProjectLifecycleStatus.ARCHIVED.value,
            )
        )
        if project is None:
            return None
        return ExistingAzureProjectHint(id=project.id, name=project.name)

    def create_project_from_azure(
        self,
        user: User,
        payload: CreateAzureDevOpsProjectRequest,
    ) -> ProjectResponse:
        client, _ = self._client_for(user)
        repo = client.get_repository(
            payload.organization, payload.azure_project, payload.repository_id
        )
        existing = self.find_existing_project(user, repo.id)
        if existing is not None:
            raise ConflictError(
                f"Repository {repo.name} is already connected as project “{existing.name}”.",
                code="azure_devops_project_exists",
            )

        branch = (payload.default_branch or repo.default_branch).strip() or repo.default_branch
        client.get_branch(payload.organization, payload.azure_project, repo.id, branch)

        personal_org = OrganizationService(self.db).ensure_personal_organization(user)
        project = Project(
            name=payload.name,
            description=payload.description,
            repository_url=repo.web_url or repo.url,
            repository_provider=RepositoryProvider.AZURE_DEVOPS.value,
            default_branch=branch,
            primary_language=payload.primary_language,
            owner_id=user.id,
            organization_id=personal_org.id,
            visibility=ProjectVisibility.PRIVATE.value,
            status=ProjectLifecycleStatus.ACTIVE.value,
            enabled_categories=list(DEFAULT_REVIEW_CATEGORIES),
            azure_organization=payload.organization,
            azure_project=payload.azure_project,
            azure_project_id=repo.project_id or None,
            azure_repository_id=repo.id,
            azure_repository_name=repo.name,
        )
        self.db.add(project)
        self.db.flush()
        self.activities.create(
            project_id=project.id,
            actor_id=user.id,
            action=ProjectActivityAction.CREATE.value,
            metadata={"source": "azure_devops"},
        )
        self.activities.create(
            project_id=project.id,
            actor_id=user.id,
            action=ProjectActivityAction.AZURE_DEVOPS_REPOSITORY_ATTACHED.value,
            metadata={
                "organization": payload.organization,
                "azure_project": payload.azure_project,
                "repository_id": repo.id,
                "repository_name": repo.name,
                "branch": branch,
            },
        )
        self.db.commit()
        self.db.refresh(project)
        return serialize_project(project)

    def refresh_repository(self, user: User, project_id: UUID) -> ProjectResponse:
        project = self.projects.get_owned(project_id, user.id)
        if project is None:
            raise NotFoundError("Project not found.")
        if project.repository_provider != RepositoryProvider.AZURE_DEVOPS.value:
            raise ValidationAppError("Project is not connected to Azure DevOps.")
        if (
            not project.azure_organization
            or not project.azure_project
            or not project.azure_repository_id
        ):
            raise ValidationAppError("Azure DevOps repository metadata is missing.")

        client, _ = self._client_for(user)
        repo = client.get_repository(
            project.azure_organization,
            project.azure_project,
            project.azure_repository_id,
        )
        project.repository_url = repo.web_url or repo.url
        project.azure_repository_name = repo.name
        project.azure_project_id = repo.project_id or project.azure_project_id
        try:
            client.get_branch(
                project.azure_organization,
                project.azure_project,
                project.azure_repository_id,
                project.default_branch,
            )
        except NotFoundError:
            project.default_branch = repo.default_branch
        self.db.add(project)
        self.activities.create(
            project_id=project.id,
            actor_id=user.id,
            action=ProjectActivityAction.UPDATE.value,
            metadata={"source": "azure_devops_refresh"},
        )
        self.db.commit()
        self.db.refresh(project)
        return serialize_project(project)

    def resolve_commit(self, user: User, project: Project, branch: str) -> str:
        if (
            not project.azure_organization
            or not project.azure_project
            or not project.azure_repository_id
        ):
            raise ValidationAppError("Azure DevOps repository metadata is missing.")
        client, _ = self._client_for(user)
        info = client.get_branch(
            project.azure_organization,
            project.azure_project,
            project.azure_repository_id,
            branch,
        )
        if not info.commit_sha:
            raise ValidationAppError("Unable to resolve commit for the selected branch.")
        return info.commit_sha

    def download_source_for_review(
        self,
        user_id: UUID,
        project: Project,
        *,
        commit_sha: str,
        review_id: UUID,
    ) -> str:
        connection = self._get_connection(user_id)
        if connection is None:
            raise ValidationAppError(
                "Azure DevOps is not connected. Reconnect to start this review."
            )
        if (
            not project.azure_organization
            or not project.azure_project
            or not project.azure_repository_id
        ):
            raise ValidationAppError("Azure DevOps repository metadata is missing.")

        token = self._access_token(connection)
        client = AzureDevOpsClient(token)
        payload = client.download_archive(
            project.azure_organization,
            project.azure_project,
            project.azure_repository_id,
            commit_sha=commit_sha,
        )
        validate_zip_upload("azure-devops-source.zip", payload)
        key = f"projects/{project.id}/reviews/{review_id}/azure-devops-source.zip"
        storage = get_storage_backend()
        storage.upload(key, BytesIO(payload), content_type="application/zip")
        connection.last_used_at = datetime.now(UTC)
        self.db.add(connection)
        self.db.commit()
        return key

    def _get_connection(self, user_id: UUID) -> AzureDevOpsConnection | None:
        return self.db.scalar(
            select(AzureDevOpsConnection).where(AzureDevOpsConnection.user_id == user_id)
        )

    def _access_token(self, connection: AzureDevOpsConnection) -> str:
        now = datetime.now(UTC)
        expires = connection.token_expires_at
        if expires is not None and expires <= now + timedelta(minutes=2):
            if not connection.refresh_token_encrypted:
                raise ValidationAppError(
                    "Azure DevOps credentials expired. Reconnect Azure DevOps."
                )
            refresh = decrypt_secret(connection.refresh_token_encrypted)
            payload = refresh_access_token(refresh)
            connection.access_token_encrypted = encrypt_secret(str(payload["access_token"]))
            if payload.get("refresh_token"):
                connection.refresh_token_encrypted = encrypt_secret(
                    str(payload["refresh_token"])
                )
            expires_in = int(payload.get("expires_in") or 3600)
            connection.token_expires_at = now + timedelta(seconds=expires_in)
            self.db.add(connection)
            self.db.commit()
        return decrypt_secret(connection.access_token_encrypted)

    def _client_for(self, user: User) -> tuple[AzureDevOpsClient, AzureDevOpsConnection]:
        connection = self._get_connection(user.id)
        if connection is None:
            raise ValidationAppError(
                "Connect Azure DevOps before browsing organizations or repositories."
            )
        token = self._access_token(connection)
        connection.last_used_at = datetime.now(UTC)
        self.db.add(connection)
        self.db.commit()
        return AzureDevOpsClient(token), connection
