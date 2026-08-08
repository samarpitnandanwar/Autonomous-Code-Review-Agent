"""GitHub integration service — ownership-scoped OAuth + repository operations."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError, ValidationAppError
from app.core.token_crypto import decrypt_secret, encrypt_secret
from app.models.enums import (
    DEFAULT_REVIEW_CATEGORIES,
    ProjectActivityAction,
    ProjectLifecycleStatus,
    ProjectVisibility,
    RepositoryProvider,
)
from app.models.github_connection import GitHubConnection
from app.models.project import Project
from app.models.user import User
from app.repositories.activity import ProjectActivityRepository
from app.repositories.project import ProjectRepository
from app.schemas.github import (
    CreateGitHubProjectRequest,
    ExistingProjectHint,
    GitHubAuthorizeResponse,
    GitHubBranch,
    GitHubBranchListResponse,
    GitHubConnectionResponse,
    GitHubRepository,
    GitHubRepositoryListResponse,
)
from app.schemas.project import ProjectResponse
from app.services.organization import OrganizationService
from app.services.github_client import GitHubClient, GitHubRepoInfo
from app.services.github_oauth import (
    build_authorize_url,
    create_oauth_state,
    exchange_code_for_token,
    frontend_redirect,
    parse_oauth_state,
)
from app.services.project import ProjectService, serialize_project


def _to_repo_schema(repo: GitHubRepoInfo) -> GitHubRepository:
    return GitHubRepository(
        id=repo.id,
        full_name=repo.full_name,
        name=repo.name,
        owner=repo.owner,
        private=repo.private,
        html_url=repo.html_url,
        description=repo.description,
        default_branch=repo.default_branch,
        language=repo.language,
        updated_at=repo.updated_at,
        visibility="private" if repo.private else "public",
    )


class GitHubService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.projects = ProjectRepository(db)
        self.activities = ProjectActivityRepository(db)
        self.project_service = ProjectService(db)

    def connection_status(self, user: User) -> GitHubConnectionResponse:
        from app.core.config import get_settings

        settings = get_settings()
        configured = bool(settings.github_client_id and settings.github_client_secret)
        connection = self._get_connection(user.id)
        if connection is None:
            return GitHubConnectionResponse(connected=False, configured=configured)
        return GitHubConnectionResponse(
            connected=True,
            configured=configured,
            github_username=connection.github_username,
            github_user_id=connection.github_user_id,
            github_avatar_url=connection.github_avatar_url,
            scopes=connection.scopes,
            connected_at=connection.created_at,
            last_used_at=connection.last_used_at,
        )

    def begin_connect(self, user: User) -> GitHubAuthorizeResponse:
        state = create_oauth_state(user.id)
        return GitHubAuthorizeResponse(authorize_url=build_authorize_url(state))

    def complete_oauth(
        self,
        *,
        code: str | None,
        state: str | None,
        error: str | None,
    ) -> str:
        if error:
            return frontend_redirect("/integrations", github="denied")
        if not code or not state:
            return frontend_redirect("/integrations", github="error")
        try:
            user_id = parse_oauth_state(state)
        except Exception:
            return frontend_redirect("/integrations", github="invalid_state")

        user = self.db.get(User, user_id)
        if user is None or not user.is_active:
            return frontend_redirect("/integrations", github="error")

        try:
            access_token, scopes = exchange_code_for_token(code)
            client = GitHubClient(access_token)
            profile = client.get_authenticated_user()
        except Exception:
            return frontend_redirect("/integrations", github="error")

        existing = self._get_connection(user.id)
        encrypted = encrypt_secret(access_token)
        now = datetime.now(UTC)
        if existing is None:
            existing = GitHubConnection(
                user_id=user.id,
                github_user_id=profile.id,
                github_username=profile.login,
                github_avatar_url=profile.avatar_url,
                access_token_encrypted=encrypted,
                scopes=scopes,
                last_used_at=now,
            )
            self.db.add(existing)
        else:
            existing.github_user_id = profile.id
            existing.github_username = profile.login
            existing.github_avatar_url = profile.avatar_url
            existing.access_token_encrypted = encrypted
            existing.scopes = scopes
            existing.last_used_at = now
            self.db.add(existing)
        self.db.commit()
        return frontend_redirect(
            "/integrations",
            github="connected",
            username=profile.login,
        )

    def disconnect(self, user: User) -> GitHubConnectionResponse:
        connection = self._get_connection(user.id)
        if connection is None:
            return self.connection_status(user)
        try:
            token = decrypt_secret(connection.access_token_encrypted)
            GitHubClient(token).revoke_authorization()
        except Exception:
            pass
        self.db.delete(connection)
        self.db.commit()
        return self.connection_status(user)

    def list_repositories(
        self,
        user: User,
        *,
        page: int = 1,
        per_page: int = 30,
        search: str | None = None,
    ) -> GitHubRepositoryListResponse:
        client = self._client_for(user)
        repos, has_more = client.list_repositories(
            page=page, per_page=per_page, search=search
        )
        return GitHubRepositoryListResponse(
            items=[_to_repo_schema(repo) for repo in repos],
            page=page,
            per_page=per_page,
            has_more=has_more,
        )

    def get_repository(self, user: User, owner: str, repo: str) -> GitHubRepository:
        client = self._client_for(user)
        return _to_repo_schema(client.get_repository(owner, repo))

    def list_branches(
        self,
        user: User,
        owner: str,
        repo: str,
        *,
        page: int = 1,
        per_page: int = 100,
    ) -> GitHubBranchListResponse:
        client = self._client_for(user)
        branches, has_more = client.list_branches(
            owner, repo, page=page, per_page=per_page
        )
        return GitHubBranchListResponse(
            items=[
                GitHubBranch(
                    name=item.name,
                    commit_sha=item.commit_sha,
                    protected=item.protected,
                )
                for item in branches
            ],
            page=page,
            per_page=per_page,
            has_more=has_more,
        )

    def find_existing_project(
        self, user: User, github_repo_id: str
    ) -> ExistingProjectHint | None:
        project = self.db.scalar(
            select(Project).where(
                Project.owner_id == user.id,
                Project.github_repo_id == github_repo_id,
                Project.status != ProjectLifecycleStatus.ARCHIVED.value,
            )
        )
        if project is None:
            return None
        return ExistingProjectHint(id=project.id, name=project.name)

    def create_project_from_github(
        self,
        user: User,
        payload: CreateGitHubProjectRequest,
    ) -> ProjectResponse:
        client = self._client_for(user)
        repo = client.get_repository(payload.owner, payload.repo)
        existing = self.find_existing_project(user, repo.id)
        if existing is not None:
            raise ConflictError(
                f"Repository {repo.full_name} is already connected as project "
                f"“{existing.name}”.",
                code="github_project_exists",
            )

        branch = (payload.default_branch or repo.default_branch).strip() or repo.default_branch
        # Validate branch exists (also pins we can resolve later).
        client.get_branch(repo.owner, repo.name, branch)

        personal_org = OrganizationService(self.db).ensure_personal_organization(user)
        project = Project(
            name=payload.name,
            description=payload.description,
            repository_url=repo.html_url,
            repository_provider=RepositoryProvider.GITHUB.value,
            default_branch=branch,
            primary_language=payload.primary_language or repo.language,
            owner_id=user.id,
            organization_id=personal_org.id,
            visibility=ProjectVisibility.PRIVATE.value,
            status=ProjectLifecycleStatus.ACTIVE.value,
            enabled_categories=list(DEFAULT_REVIEW_CATEGORIES),
            github_owner=repo.owner,
            github_repo=repo.name,
            github_repo_id=repo.id,
        )
        self.db.add(project)
        self.db.flush()
        self.activities.create(
            project_id=project.id,
            actor_id=user.id,
            action=ProjectActivityAction.CREATE.value,
            metadata={"source": "github"},
        )
        self.activities.create(
            project_id=project.id,
            actor_id=user.id,
            action=ProjectActivityAction.GITHUB_REPOSITORY_ATTACHED.value,
            metadata={
                "owner": repo.owner,
                "repo": repo.name,
                "repo_id": repo.id,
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
        if project.repository_provider != RepositoryProvider.GITHUB.value:
            raise ValidationAppError("Project is not connected to GitHub.")
        if not project.github_owner or not project.github_repo:
            raise ValidationAppError("GitHub repository metadata is missing.")

        client = self._client_for(user)
        repo = client.get_repository(project.github_owner, project.github_repo)
        project.repository_url = repo.html_url
        project.github_owner = repo.owner
        project.github_repo = repo.name
        project.github_repo_id = repo.id
        if not project.primary_language and repo.language:
            project.primary_language = repo.language
        # Keep user's selected default branch unless it disappeared.
        try:
            client.get_branch(repo.owner, repo.name, project.default_branch)
        except NotFoundError:
            project.default_branch = repo.default_branch
        self.db.add(project)
        self.activities.create(
            project_id=project.id,
            actor_id=user.id,
            action=ProjectActivityAction.UPDATE.value,
            metadata={"source": "github_refresh"},
        )
        self.db.commit()
        self.db.refresh(project)
        return serialize_project(project)

    def resolve_commit(self, user: User, project: Project, branch: str) -> str:
        if not project.github_owner or not project.github_repo:
            raise ValidationAppError("GitHub repository metadata is missing.")
        client = self._client_for(user)
        info = client.get_branch(project.github_owner, project.github_repo, branch)
        return info.commit_sha

    def download_source_for_review(
        self,
        user_id: UUID,
        project: Project,
        *,
        commit_sha: str,
        review_id: UUID,
    ) -> str:
        """Download zipball for commit SHA and store it. Returns storage key."""
        from io import BytesIO

        from app.services.zip_validation import validate_zip_upload
        from app.storage import get_storage_backend

        connection = self._get_connection(user_id)
        if connection is None:
            raise ValidationAppError(
                "GitHub is not connected. Reconnect GitHub to start this review."
            )
        if not project.github_owner or not project.github_repo:
            raise ValidationAppError("GitHub repository metadata is missing.")

        token = decrypt_secret(connection.access_token_encrypted)
        client = GitHubClient(token)
        payload = client.download_archive(
            project.github_owner,
            project.github_repo,
            commit_sha,
        )
        validate_zip_upload("github-source.zip", payload)
        key = f"projects/{project.id}/reviews/{review_id}/github-source.zip"
        storage = get_storage_backend()
        storage.upload(key, BytesIO(payload), content_type="application/zip")
        connection.last_used_at = datetime.now(UTC)
        self.db.add(connection)
        self.db.commit()
        return key

    def _get_connection(self, user_id: UUID) -> GitHubConnection | None:
        return self.db.scalar(
            select(GitHubConnection).where(GitHubConnection.user_id == user_id)
        )

    def _client_for(self, user: User) -> GitHubClient:
        connection = self._get_connection(user.id)
        if connection is None:
            raise ValidationAppError(
                "Connect your GitHub account before browsing repositories."
            )
        token = decrypt_secret(connection.access_token_encrypted)
        connection.last_used_at = datetime.now(UTC)
        self.db.add(connection)
        self.db.commit()
        return GitHubClient(token)
