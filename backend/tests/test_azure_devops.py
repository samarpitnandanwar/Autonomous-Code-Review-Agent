"""Phase 11 Azure DevOps integration tests (mocked Microsoft / ADO APIs)."""

from __future__ import annotations

import io
import os
import uuid
import zipfile
from collections.abc import Generator
from datetime import UTC, datetime, timedelta
from unittest.mock import patch

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+psycopg2://codeguardian:codeguardian@localhost:5432/codeguardian_test",
)

os.environ["JWT_SECRET"] = "test-secret-key-phase11"
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ["CORS_ORIGINS"] = "http://localhost:3000"
os.environ["FRONTEND_URL"] = "http://localhost:3000"
os.environ["REFRESH_COOKIE_SECURE"] = "false"
os.environ["AZURE_DEVOPS_CLIENT_ID"] = "ado-client-id"
os.environ["AZURE_DEVOPS_CLIENT_SECRET"] = "ado-client-secret"
os.environ["AZURE_DEVOPS_TENANT_ID"] = "common"
os.environ["AZURE_DEVOPS_REDIRECT_URI"] = (
    "http://localhost:8000/api/v1/azure-devops/callback"
)
os.environ["TOKEN_ENCRYPTION_KEY"] = "phase11-token-encryption-secret"
os.environ["UPLOAD_STORAGE_PATH"] = "/tmp/codeguardian-test-uploads-phase11"
os.environ["REVIEW_INLINE"] = "true"
os.environ["MAX_AZURE_DEVOPS_SOURCE_MB"] = "1"

from app.core.config import get_settings

get_settings.cache_clear()

from app.core.security import create_access_token, hash_password
from app.core.token_crypto import decrypt_secret, encrypt_secret
from app.db.session import Base, get_db
from app.main import app
from app.models import AzureDevOpsConnection, Project, User  # noqa: F401
from app.models.user import User as UserModel
from app.services.azure_devops_oauth import create_oauth_state, parse_oauth_state


def _personal_org(db, user):
    from app.services.organization import OrganizationService
    org = OrganizationService(db).ensure_personal_organization(user)
    db.commit()
    return org


def _ensure_test_database() -> None:
    admin_url = "postgresql+psycopg2://codeguardian:codeguardian@localhost:5432/postgres"
    admin_engine = create_engine(admin_url, isolation_level="AUTOCOMMIT")
    with admin_engine.connect() as conn:
        exists = conn.execute(
            text("SELECT 1 FROM pg_database WHERE datname = 'codeguardian_test'")
        ).scalar()
        if not exists:
            conn.execute(text("CREATE DATABASE codeguardian_test OWNER codeguardian"))
    admin_engine.dispose()


_ensure_test_database()

engine = create_engine(TEST_DATABASE_URL, pool_pre_ping=True)
TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


@pytest.fixture(autouse=True)
def setup_database() -> Generator[None, None, None]:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)
    get_settings.cache_clear()


@pytest.fixture(autouse=True)
def _isolate_settings(monkeypatch: pytest.MonkeyPatch) -> Generator[None, None, None]:
    """Prevent Phase 11 env overrides from leaking into later test modules."""
    monkeypatch.setenv("JWT_SECRET", "test-secret-key-phase11")
    monkeypatch.setenv("UPLOAD_STORAGE_PATH", "/tmp/codeguardian-test-uploads-phase11")
    monkeypatch.setenv("REVIEW_INLINE", "true")
    monkeypatch.setenv("MAX_AZURE_DEVOPS_SOURCE_MB", "1")
    monkeypatch.setenv("AZURE_DEVOPS_CLIENT_ID", "ado-client-id")
    monkeypatch.setenv("AZURE_DEVOPS_CLIENT_SECRET", "ado-client-secret")
    monkeypatch.setenv("AZURE_DEVOPS_TENANT_ID", "common")
    monkeypatch.setenv(
        "AZURE_DEVOPS_REDIRECT_URI",
        "http://localhost:8000/api/v1/azure-devops/callback",
    )
    monkeypatch.setenv("TOKEN_ENCRYPTION_KEY", "phase11-token-encryption-secret")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture()
def db() -> Generator[Session, None, None]:
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(db: Session) -> Generator[TestClient, None, None]:
    def override_get_db() -> Generator[Session, None, None]:
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def _auth_headers(db: Session, email: str | None = None) -> tuple[dict[str, str], UserModel]:
    user = UserModel(
        email=email or f"user-{uuid.uuid4().hex[:8]}@example.com",
        password_hash=hash_password("SecurePass1"),
        first_name="Test",
        last_name="User",
        is_active=True,
        is_verified=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_access_token(subject=user.id, settings=get_settings())
    return {"Authorization": f"Bearer {token}"}, user


def _make_zip_bytes() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("repo/app.py", "print('ado')\n")
    return buffer.getvalue()


def _install_connection(
    db: Session, user: UserModel, token: str = "ado_access_token"
) -> AzureDevOpsConnection:
    connection = AzureDevOpsConnection(
        user_id=user.id,
        ado_subject_id="subject-1",
        display_name="Dev User",
        email="dev@example.com",
        organization="contoso",
        organization_id="org-1",
        access_token_encrypted=encrypt_secret(token),
        refresh_token_encrypted=encrypt_secret("ado_refresh_token"),
        token_expires_at=datetime.now(UTC) + timedelta(hours=1),
        scopes="user_impersonation",
        last_used_at=datetime.now(UTC),
    )
    db.add(connection)
    db.commit()
    db.refresh(connection)
    return connection


def _patch_ado_http(handler):
    transport = httpx.MockTransport(handler)
    real_client = httpx.Client

    def factory(*args, **kwargs):
        kwargs = dict(kwargs)
        kwargs["transport"] = transport
        return real_client(*args, **kwargs)

    return (
        patch("app.services.azure_devops_oauth.httpx.Client", side_effect=factory),
        patch("app.services.azure_devops_client.httpx.Client", side_effect=factory),
    )


def test_oauth_state_csrf(db: Session) -> None:
    _, user = _auth_headers(db)
    state = create_oauth_state(user.id)
    assert parse_oauth_state(state) == user.id
    with pytest.raises(Exception):
        parse_oauth_state("bad." + state)


def test_connect_returns_authorize_url(client: TestClient, db: Session) -> None:
    headers, _ = _auth_headers(db)
    response = client.get("/api/v1/azure-devops/connect", headers=headers)
    assert response.status_code == 200
    url = response.json()["authorize_url"]
    assert "login.microsoftonline.com" in url
    assert "client_id=ado-client-id" in url
    assert "state=" in url


def test_callback_invalid_state(client: TestClient) -> None:
    response = client.get(
        "/api/v1/azure-devops/callback",
        params={"code": "x", "state": "bad"},
        follow_redirects=False,
    )
    assert response.status_code == 302
    assert "azure=invalid_state" in response.headers["location"]


def test_callback_denied(client: TestClient) -> None:
    response = client.get(
        "/api/v1/azure-devops/callback",
        params={"error": "access_denied"},
        follow_redirects=False,
    )
    assert response.status_code == 302
    assert "azure=denied" in response.headers["location"]


def test_oauth_callback_success(client: TestClient, db: Session) -> None:
    _, user = _auth_headers(db)
    state = create_oauth_state(user.id)

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if "oauth2/v2.0/token" in url:
            return httpx.Response(
                200,
                json={
                    "access_token": "ado_live_token",
                    "refresh_token": "ado_live_refresh",
                    "expires_in": 3600,
                    "scope": "user_impersonation",
                },
            )
        if "/_apis/profile/profiles/me" in url:
            return httpx.Response(
                200,
                json={
                    "id": "subject-99",
                    "displayName": "Ada Lovelace",
                    "emailAddress": "ada@example.com",
                },
            )
        if "/_apis/accounts" in url:
            return httpx.Response(
                200,
                json={
                    "value": [
                        {
                            "accountId": "org-99",
                            "accountName": "fabrikam",
                            "accountUri": "https://dev.azure.com/fabrikam",
                        }
                    ]
                },
            )
        return httpx.Response(404, json={"message": "missing"})

    oauth_patch, api_patch = _patch_ado_http(handler)
    with oauth_patch, api_patch:
        response = client.get(
            "/api/v1/azure-devops/callback",
            params={"code": "good", "state": state},
            follow_redirects=False,
        )
    assert response.status_code == 302
    assert "azure=connected" in response.headers["location"]
    connection = db.query(AzureDevOpsConnection).filter_by(user_id=user.id).one()
    assert connection.display_name == "Ada Lovelace"
    assert connection.organization == "fabrikam"
    assert decrypt_secret(connection.access_token_encrypted) == "ado_live_token"
    assert "ado_live_token" not in response.headers["location"]


def test_connection_ownership_no_token_leak(client: TestClient, db: Session) -> None:
    headers_a, user_a = _auth_headers(db, email="a11@example.com")
    headers_b, user_b = _auth_headers(db, email="b11@example.com")
    _install_connection(db, user_a, token="secret_a")
    _install_connection(db, user_b, token="secret_b")
    body_a = client.get("/api/v1/azure-devops/connection", headers=headers_a).json()
    body_b = client.get("/api/v1/azure-devops/connection", headers=headers_b).json()
    assert body_a["connected"] is True
    assert body_b["connected"] is True
    assert "secret_a" not in str(body_a)
    assert "secret_b" not in str(body_b)


def test_list_organizations_and_projects(client: TestClient, db: Session) -> None:
    headers, user = _auth_headers(db)
    _install_connection(db, user)

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if "/_apis/accounts" in url:
            return httpx.Response(
                200,
                json={
                    "value": [
                        {"accountId": "1", "accountName": "contoso"},
                        {"accountId": "2", "accountName": "fabrikam"},
                    ]
                },
            )
        if "/_apis/projects" in url:
            return httpx.Response(
                200,
                json={
                    "value": [
                        {
                            "id": "p1",
                            "name": "WebApp",
                            "description": "Main",
                            "visibility": "private",
                            "lastUpdateTime": "2026-01-01T00:00:00Z",
                        }
                    ]
                },
            )
        return httpx.Response(404)

    oauth_patch, api_patch = _patch_ado_http(handler)
    with oauth_patch, api_patch:
        orgs = client.get("/api/v1/azure-devops/organizations", headers=headers)
        projects = client.get(
            "/api/v1/azure-devops/organizations/contoso/projects",
            headers=headers,
        )
    assert orgs.status_code == 200
    assert len(orgs.json()["items"]) == 2
    assert projects.status_code == 200
    assert projects.json()["items"][0]["name"] == "WebApp"


def test_list_repositories_and_branches(client: TestClient, db: Session) -> None:
    headers, user = _auth_headers(db)
    _install_connection(db, user)

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path.endswith("/git/repositories") and "repo-1" not in path:
            return httpx.Response(
                200,
                json={
                    "value": [
                        {
                            "id": "repo-1",
                            "name": "api",
                            "webUrl": "https://dev.azure.com/contoso/WebApp/_git/api",
                            "defaultBranch": "refs/heads/main",
                            "project": {"id": "p1", "name": "WebApp"},
                        }
                    ]
                },
            )
        if path.endswith("/git/repositories/repo-1"):
            return httpx.Response(
                200,
                json={
                    "id": "repo-1",
                    "name": "api",
                    "webUrl": "https://dev.azure.com/contoso/WebApp/_git/api",
                    "defaultBranch": "refs/heads/main",
                    "project": {"id": "p1", "name": "WebApp"},
                },
            )
        if path.endswith("/refs"):
            return httpx.Response(
                200,
                json={
                    "value": [
                        {"name": "refs/heads/main", "objectId": "sha-main"},
                        {"name": "refs/heads/develop", "objectId": "sha-dev"},
                    ]
                },
            )
        return httpx.Response(404)

    oauth_patch, api_patch = _patch_ado_http(handler)
    with oauth_patch, api_patch:
        repos = client.get(
            "/api/v1/azure-devops/organizations/contoso/projects/WebApp/repositories",
            headers=headers,
        )
        branches = client.get(
            "/api/v1/azure-devops/organizations/contoso/projects/WebApp/repositories/repo-1/branches",
            headers=headers,
        )
    assert repos.status_code == 200
    assert repos.json()["items"][0]["id"] == "repo-1"
    assert branches.status_code == 200
    assert branches.json()["items"][0]["commit_sha"] == "sha-main"


def test_create_project_duplicate_and_ownership(client: TestClient, db: Session) -> None:
    headers, user = _auth_headers(db)
    headers_b, _ = _auth_headers(db, email="intruder11@example.com")
    _install_connection(db, user)

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path.endswith("/git/repositories/repo-1"):
            return httpx.Response(
                200,
                json={
                    "id": "repo-1",
                    "name": "api",
                    "webUrl": "https://dev.azure.com/contoso/WebApp/_git/api",
                    "defaultBranch": "refs/heads/main",
                    "project": {"id": "p1", "name": "WebApp"},
                },
            )
        if path.endswith("/refs"):
            return httpx.Response(
                200,
                json={"value": [{"name": "refs/heads/main", "objectId": "abc"}]},
            )
        return httpx.Response(404)

    oauth_patch, api_patch = _patch_ado_http(handler)
    with oauth_patch, api_patch:
        created = client.post(
            "/api/v1/azure-devops/projects",
            headers=headers,
            json={
                "name": "API",
                "organization": "contoso",
                "azure_project": "WebApp",
                "repository_id": "repo-1",
                "default_branch": "main",
            },
        )
        assert created.status_code == 201
        body = created.json()
        assert body["repository_provider"] == "azure_devops"
        assert body["azure_repository_id"] == "repo-1"

        duplicate = client.post(
            "/api/v1/azure-devops/projects",
            headers=headers,
            json={
                "name": "API 2",
                "organization": "contoso",
                "azure_project": "WebApp",
                "repository_id": "repo-1",
            },
        )
        assert duplicate.status_code == 409

        forbidden = client.post(
            f"/api/v1/azure-devops/projects/{body['id']}/refresh",
            headers=headers_b,
        )
        assert forbidden.status_code == 404


def test_rate_limit(client: TestClient, db: Session) -> None:
    headers, user = _auth_headers(db)
    _install_connection(db, user)

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, json={"message": "rate limited"})

    oauth_patch, api_patch = _patch_ado_http(handler)
    with oauth_patch, api_patch:
        response = client.get("/api/v1/azure-devops/organizations", headers=headers)
    assert response.status_code == 429
    assert response.json()["code"] == "azure_devops_rate_limited"


def test_commit_pinning_and_review(client: TestClient, db: Session) -> None:
    headers, user = _auth_headers(db)
    _install_connection(db, user)
    project = Project(
        name="ADO Review",
        repository_provider="azure_devops",
        default_branch="main",
        owner_id=user.id,
        organization_id=_personal_org(db, user).id,
        visibility="PRIVATE",
        azure_organization="contoso",
        azure_project="WebApp",
        azure_project_id="p1",
        azure_repository_id="repo-1",
        azure_repository_name="api",
        repository_url="https://dev.azure.com/contoso/WebApp/_git/api",
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    archive = _make_zip_bytes()

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path.endswith("/refs"):
            return httpx.Response(
                200,
                json={
                    "value": [
                        {"name": "refs/heads/main", "objectId": "deadbeefado"},
                    ]
                },
            )
        if path.endswith("/items"):
            assert request.url.params.get("versionDescriptor.version") == "deadbeefado"
            assert request.url.params.get("versionDescriptor.versionType") == "commit"
            return httpx.Response(200, content=archive)
        return httpx.Response(404)

    oauth_patch, api_patch = _patch_ado_http(handler)
    with (
        oauth_patch,
        api_patch,
        patch(
            "app.review_engine.pipeline.call_ai_analysis",
            return_value=([], False, "unavailable"),
        ),
    ):
        response = client.post(
            f"/api/v1/projects/{project.id}/reviews/start",
            headers=headers,
            json={"branch": "main"},
        )
    assert response.status_code == 201
    body = response.json()
    assert body["commit_sha"] == "deadbeefado"
    assert body["source_provider"] == "azure_devops"
    assert body["status"] in {"completed", "partial"}
    db.refresh(project)
    assert project.last_analyzed_commit == "deadbeefado"


def test_source_size_limit(client: TestClient, db: Session) -> None:
    headers, user = _auth_headers(db)
    _install_connection(db, user)
    project = Project(
        name="Huge ADO",
        repository_provider="azure_devops",
        default_branch="main",
        owner_id=user.id,
        organization_id=_personal_org(db, user).id,
        visibility="PRIVATE",
        azure_organization="contoso",
        azure_project="WebApp",
        azure_repository_id="repo-huge",
        azure_repository_name="huge",
    )
    db.add(project)
    db.commit()
    db.refresh(project)

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/refs"):
            return httpx.Response(
                200,
                json={"value": [{"name": "refs/heads/main", "objectId": "big"}]},
            )
        return httpx.Response(200, content=b"x" * (1024 * 1024 + 10_000))

    oauth_patch, api_patch = _patch_ado_http(handler)
    with oauth_patch, api_patch:
        response = client.post(
            f"/api/v1/projects/{project.id}/reviews/start",
            headers=headers,
            json={"branch": "main"},
        )
    assert response.status_code == 201
    detail = client.get(
        f"/api/v1/reviews/{response.json()['id']}",
        headers=headers,
    ).json()
    assert detail["status"] == "failed"
    assert "exceeds the current review limits" in (detail.get("error_message") or "")


def test_disconnect_keeps_projects(client: TestClient, db: Session) -> None:
    headers, user = _auth_headers(db)
    _install_connection(db, user)
    project = Project(
        name="Keep ADO",
        repository_provider="azure_devops",
        default_branch="main",
        owner_id=user.id,
        organization_id=_personal_org(db, user).id,
        visibility="PRIVATE",
        azure_organization="contoso",
        azure_project="WebApp",
        azure_repository_id="repo-1",
        azure_repository_name="api",
    )
    db.add(project)
    db.commit()
    response = client.delete("/api/v1/azure-devops/connection", headers=headers)
    assert response.status_code == 200
    assert response.json()["connected"] is False
    assert db.get(Project, project.id) is not None


def test_requires_connection(client: TestClient, db: Session) -> None:
    headers, _ = _auth_headers(db)
    response = client.get("/api/v1/azure-devops/organizations", headers=headers)
    assert response.status_code == 422
