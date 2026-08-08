"""Phase 10 GitHub integration tests (mocked GitHub API)."""

from __future__ import annotations

import io
import json
import os
import uuid
import zipfile
from collections.abc import Generator
from datetime import UTC, datetime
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

os.environ["JWT_SECRET"] = "test-secret-key-phase10"
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ["CORS_ORIGINS"] = "http://localhost:3000"
os.environ["FRONTEND_URL"] = "http://localhost:3000"
os.environ["REFRESH_COOKIE_SECURE"] = "false"
os.environ["GITHUB_CLIENT_ID"] = "test-client-id"
os.environ["GITHUB_CLIENT_SECRET"] = "test-client-secret"
os.environ["GITHUB_REDIRECT_URI"] = "http://localhost:8000/api/v1/github/callback"
os.environ["TOKEN_ENCRYPTION_KEY"] = "phase10-token-encryption-secret"
os.environ["UPLOAD_STORAGE_PATH"] = "/tmp/codeguardian-test-uploads-phase10"
os.environ["REVIEW_INLINE"] = "true"
os.environ["MAX_GITHUB_SOURCE_MB"] = "1"

from app.core.config import get_settings

get_settings.cache_clear()

from app.core.security import create_access_token, hash_password
from app.core.token_crypto import decrypt_secret, encrypt_secret
from app.db.session import Base, get_db
from app.main import app
from app.models import GitHubConnection, Project, User  # noqa: F401
from app.models.user import User as UserModel
from app.services.github_oauth import create_oauth_state, parse_oauth_state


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
    monkeypatch.setenv("JWT_SECRET", "test-secret-key-phase10")
    monkeypatch.setenv("UPLOAD_STORAGE_PATH", "/tmp/codeguardian-test-uploads-phase10")
    monkeypatch.setenv("REVIEW_INLINE", "true")
    monkeypatch.setenv("MAX_GITHUB_SOURCE_MB", "1")
    monkeypatch.setenv("GITHUB_CLIENT_ID", "test-client-id")
    monkeypatch.setenv("GITHUB_CLIENT_SECRET", "test-client-secret")
    monkeypatch.setenv(
        "GITHUB_REDIRECT_URI",
        "http://localhost:8000/api/v1/github/callback",
    )
    monkeypatch.setenv("TOKEN_ENCRYPTION_KEY", "phase10-token-encryption-secret")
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


def _make_zip_bytes(files: dict[str, str] | None = None) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        payload = files or {"repo/app.py": "print('hello')\n"}
        for name, content in payload.items():
            archive.writestr(name, content)
    return buffer.getvalue()


def _install_connection(db: Session, user: UserModel, token: str = "gho_test_token") -> GitHubConnection:
    connection = GitHubConnection(
        user_id=user.id,
        github_user_id="12345",
        github_username="octocat",
        github_avatar_url="https://github.com/octocat.png",
        access_token_encrypted=encrypt_secret(token),
        scopes="read:user,repo",
        last_used_at=datetime.now(UTC),
    )
    db.add(connection)
    db.commit()
    db.refresh(connection)
    return connection


def _patch_github_http(handler):
    """Patch httpx clients used by OAuth + GitHub API without recursion."""
    transport = httpx.MockTransport(handler)
    real_client = httpx.Client

    def factory(*args, **kwargs):
        kwargs = dict(kwargs)
        kwargs["transport"] = transport
        # Preserve caller base_url/headers/timeout when provided.
        return real_client(*args, **kwargs)

    return (
        patch("app.services.github_oauth.httpx.Client", side_effect=factory),
        patch("app.services.github_client.httpx.Client", side_effect=factory),
    )


def test_token_encryption_roundtrip() -> None:
    encrypted = encrypt_secret("gho_secret_value")
    assert "gho_secret_value" not in encrypted
    assert decrypt_secret(encrypted) == "gho_secret_value"


def test_oauth_state_roundtrip_and_csrf(db: Session) -> None:
    headers, user = _auth_headers(db)
    state = create_oauth_state(user.id)
    assert parse_oauth_state(state) == user.id
    with pytest.raises(Exception):
        parse_oauth_state("tampered." + state)


def test_connect_returns_authorize_url(client: TestClient, db: Session) -> None:
    headers, _ = _auth_headers(db)
    response = client.get("/api/v1/github/connect", headers=headers)
    assert response.status_code == 200
    url = response.json()["authorize_url"]
    assert "github.com/login/oauth/authorize" in url
    assert "client_id=test-client-id" in url
    assert "state=" in url


def test_callback_invalid_state_redirects(client: TestClient) -> None:
    response = client.get(
        "/api/v1/github/callback",
        params={"code": "abc", "state": "bad"},
        follow_redirects=False,
    )
    assert response.status_code == 302
    assert "github=invalid_state" in response.headers["location"]


def test_callback_denied_redirects(client: TestClient) -> None:
    response = client.get(
        "/api/v1/github/callback",
        params={"error": "access_denied"},
        follow_redirects=False,
    )
    assert response.status_code == 302
    assert "github=denied" in response.headers["location"]


def test_oauth_callback_success(client: TestClient, db: Session) -> None:
    headers, user = _auth_headers(db)
    state = create_oauth_state(user.id)

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if "access_token" in url:
            return httpx.Response(
                200,
                json={"access_token": "gho_live_token", "scope": "read:user,repo"},
            )
        if request.url.path == "/user" or url.rstrip("/").endswith("/user"):
            return httpx.Response(
                200,
                json={"id": 99, "login": "octocat", "avatar_url": "https://x"},
            )
        return httpx.Response(404, json={"message": "not found"})

    oauth_patch, api_patch = _patch_github_http(handler)
    with oauth_patch, api_patch:
        response = client.get(
            "/api/v1/github/callback",
            params={"code": "good-code", "state": state},
            follow_redirects=False,
        )

    assert response.status_code == 302
    assert "github=connected" in response.headers["location"]
    connection = db.query(GitHubConnection).filter_by(user_id=user.id).one()
    assert connection.github_username == "octocat"
    assert decrypt_secret(connection.access_token_encrypted) == "gho_live_token"
    assert "gho_live_token" not in response.headers["location"]


def test_connection_ownership_isolation(client: TestClient, db: Session) -> None:
    headers_a, user_a = _auth_headers(db, email="a10@example.com")
    headers_b, user_b = _auth_headers(db, email="b10@example.com")
    _install_connection(db, user_a, token="gho_a")
    _install_connection(db, user_b, token="gho_b")

    status_a = client.get("/api/v1/github/connection", headers=headers_a).json()
    status_b = client.get("/api/v1/github/connection", headers=headers_b).json()
    assert status_a["github_username"] == "octocat"
    assert status_b["connected"] is True
    # Response must not include tokens.
    assert "token" not in json.dumps(status_a).lower() or "access_token" not in json.dumps(
        status_a
    ).lower()
    body = json.dumps(status_a)
    assert "gho_a" not in body
    assert "gho_b" not in body


def test_list_repositories_paginated(client: TestClient, db: Session) -> None:
    headers, user = _auth_headers(db)
    _install_connection(db, user)

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["Authorization"] == "Bearer gho_test_token"
        assert request.url.params.get("page") == "1"
        return httpx.Response(
            200,
            json=[
                {
                    "id": 1,
                    "full_name": "octocat/hello",
                    "name": "hello",
                    "owner": {"login": "octocat"},
                    "private": False,
                    "html_url": "https://github.com/octocat/hello",
                    "description": "demo",
                    "default_branch": "main",
                    "language": "Python",
                    "updated_at": "2026-01-01T00:00:00Z",
                }
            ],
        )

    oauth_patch, api_patch = _patch_github_http(handler)
    with oauth_patch, api_patch:
        response = client.get(
            "/api/v1/github/repositories",
            headers=headers,
            params={"page": 1, "per_page": 30},
        )
    assert response.status_code == 200
    payload = response.json()
    assert payload["items"][0]["full_name"] == "octocat/hello"
    assert payload["has_more"] is False


def test_list_branches(client: TestClient, db: Session) -> None:
    headers, user = _auth_headers(db)
    _install_connection(db, user)

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json=[
                {"name": "main", "commit": {"sha": "abc123"}, "protected": True},
                {"name": "develop", "commit": {"sha": "def456"}, "protected": False},
            ],
        )

    oauth_patch, api_patch = _patch_github_http(handler)
    with oauth_patch, api_patch:
        response = client.get(
            "/api/v1/github/repositories/octocat/hello/branches",
            headers=headers,
        )
    assert response.status_code == 200
    assert response.json()["items"][0]["commit_sha"] == "abc123"


def test_create_github_project_and_duplicate(client: TestClient, db: Session) -> None:
    headers, user = _auth_headers(db)
    _install_connection(db, user)

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/branches/main"):
            return httpx.Response(
                200,
                json={"name": "main", "commit": {"sha": "pin123"}, "protected": False},
            )
        return httpx.Response(
            200,
            json={
                "id": 42,
                "full_name": "octocat/hello",
                "name": "hello",
                "owner": {"login": "octocat"},
                "private": False,
                "html_url": "https://github.com/octocat/hello",
                "description": "demo",
                "default_branch": "main",
                "language": "Python",
                "updated_at": "2026-01-01T00:00:00Z",
            },
        )

    oauth_patch, api_patch = _patch_github_http(handler)
    with oauth_patch, api_patch:
        created = client.post(
            "/api/v1/github/projects",
            headers=headers,
            json={
                "name": "Hello Project",
                "owner": "octocat",
                "repo": "hello",
                "default_branch": "main",
            },
        )
        assert created.status_code == 201
        body = created.json()
        assert body["repository_provider"] == "github"
        assert body["github_repo_id"] == "42"
        assert body["github_owner"] == "octocat"

        duplicate = client.post(
            "/api/v1/github/projects",
            headers=headers,
            json={
                "name": "Hello Again",
                "owner": "octocat",
                "repo": "hello",
            },
        )
        assert duplicate.status_code == 409


def test_github_project_ownership(client: TestClient, db: Session) -> None:
    headers_a, user_a = _auth_headers(db, email="owner10@example.com")
    headers_b, _user_b = _auth_headers(db, email="intruder10@example.com")
    project = Project(
        name="Private GH",
        repository_provider="github",
        default_branch="main",
        owner_id=user_a.id,
        organization_id=_personal_org(db, user_a).id,
        visibility="PRIVATE",
        github_owner="octocat",
        github_repo="hello",
        github_repo_id="42",
        repository_url="https://github.com/octocat/hello",
    )
    db.add(project)
    db.commit()

    forbidden = client.post(
        f"/api/v1/github/projects/{project.id}/refresh",
        headers=headers_b,
    )
    assert forbidden.status_code == 404


def test_rate_limit_handling(client: TestClient, db: Session) -> None:
    headers, user = _auth_headers(db)
    _install_connection(db, user)

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            403,
            headers={"X-RateLimit-Remaining": "0", "X-RateLimit-Reset": "9999999999"},
            json={"message": "API rate limit exceeded"},
        )

    oauth_patch, api_patch = _patch_github_http(handler)
    with oauth_patch, api_patch:
        response = client.get("/api/v1/github/repositories", headers=headers)
    assert response.status_code == 429
    assert response.json()["code"] == "github_rate_limited"
    assert "gho_" not in response.text


def test_source_size_limit(client: TestClient, db: Session) -> None:
    headers, user = _auth_headers(db)
    _install_connection(db, user)
    project = Project(
        name="Huge",
        repository_provider="github",
        default_branch="main",
        owner_id=user.id,
        organization_id=_personal_org(db, user).id,
        visibility="PRIVATE",
        github_owner="octocat",
        github_repo="huge",
        github_repo_id="99",
        repository_url="https://github.com/octocat/huge",
    )
    db.add(project)
    db.commit()
    db.refresh(project)

    def handler(request: httpx.Request) -> httpx.Response:
        if "/branches/" in request.url.path:
            return httpx.Response(
                200,
                json={"name": "main", "commit": {"sha": "bigsha"}, "protected": False},
            )
        # Oversized zipball stream (~1.5 MB > 1 MB limit)
        return httpx.Response(200, content=b"x" * (1024 * 1024 + 50_000))

    oauth_patch, api_patch = _patch_github_http(handler)
    with oauth_patch, api_patch:
        response = client.post(
            f"/api/v1/projects/{project.id}/reviews/start",
            headers=headers,
            json={"branch": "main"},
        )
    # Start may succeed creating review then fail in pipeline, or fail on resolve.
    assert response.status_code in {200, 201, 400, 422}
    if response.status_code in {200, 201}:
        detail = client.get(
            f"/api/v1/reviews/{response.json()['id']}",
            headers=headers,
        ).json()
        assert detail["status"] == "failed"
        assert "exceeds the current review limits" in (detail.get("error_message") or "")


def test_commit_pinning_and_github_review(client: TestClient, db: Session) -> None:
    headers, user = _auth_headers(db)
    _install_connection(db, user)
    project = Project(
        name="Pinned",
        repository_provider="github",
        default_branch="main",
        owner_id=user.id,
        organization_id=_personal_org(db, user).id,
        visibility="PRIVATE",
        github_owner="octocat",
        github_repo="hello",
        github_repo_id="7",
        repository_url="https://github.com/octocat/hello",
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    archive = _make_zip_bytes({"hello/app.py": "x = 1\n"})

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path.endswith("/branches/main"):
            return httpx.Response(
                200,
                json={
                    "name": "main",
                    "commit": {"sha": "deadbeefcafebabe"},
                    "protected": False,
                },
            )
        if "/zipball/" in path:
            assert path.endswith("/zipball/deadbeefcafebabe")
            return httpx.Response(200, content=archive)
        return httpx.Response(404, json={"message": "missing"})

    oauth_patch, api_patch = _patch_github_http(handler)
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
    assert body["commit_sha"] == "deadbeefcafebabe"
    assert body["source_provider"] == "github"
    assert body["repository_full_name"] == "octocat/hello"
    assert body["status"] in {"completed", "partial"}
    db.refresh(project)
    assert project.last_analyzed_commit == "deadbeefcafebabe"


def test_disconnect_keeps_projects(client: TestClient, db: Session) -> None:
    headers, user = _auth_headers(db)
    _install_connection(db, user)
    project = Project(
        name="Keep Me",
        repository_provider="github",
        default_branch="main",
        owner_id=user.id,
        organization_id=_personal_org(db, user).id,
        visibility="PRIVATE",
        github_owner="octocat",
        github_repo="hello",
        github_repo_id="7",
    )
    db.add(project)
    db.commit()

    with patch.object(
        __import__("app.services.github_client", fromlist=["GitHubClient"]).GitHubClient,
        "revoke_authorization",
        return_value=None,
    ):
        response = client.delete("/api/v1/github/connection", headers=headers)
    assert response.status_code == 200
    assert response.json()["connected"] is False
    assert db.get(Project, project.id) is not None


def test_repositories_require_connection(client: TestClient, db: Session) -> None:
    headers, _ = _auth_headers(db)
    response = client.get("/api/v1/github/repositories", headers=headers)
    assert response.status_code == 422
