"""Phase 5 project management API tests."""

from __future__ import annotations

import io
import os
import uuid
import zipfile
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+psycopg2://codeguardian:codeguardian@localhost:5432/codeguardian_test",
)

os.environ["JWT_SECRET"] = "test-secret-key-phase5"
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ["CORS_ORIGINS"] = "http://localhost:3000"
os.environ["FRONTEND_URL"] = "http://localhost:3000"
os.environ["UPLOAD_STORAGE_PATH"] = "/tmp/codeguardian-test-uploads"

from app.core.config import get_settings

get_settings.cache_clear()

from app.core.security import create_access_token, hash_password
from app.db.session import Base, get_db
from app.main import app
from app.models import (  # noqa: F401
    AuthSession,
    Project,
    ProjectActivity,
    Review,
    ReviewFinding,
    User,
)
from app.models.user import User as UserModel
from app.services.zip_validation import validate_zip_upload
from app.core.exceptions import ValidationAppError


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


def _auth_headers(db: Session, email: str | None = None) -> dict[str, str]:
    email = email or f"user-{uuid.uuid4().hex[:8]}@example.com"
    user = UserModel(
        email=email,
        password_hash=hash_password("SecurePass1"),
        first_name="Test",
        last_name="User",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_access_token(subject=user.id, settings=get_settings())
    return {"Authorization": f"Bearer {token}"}


def _create_project(client: TestClient, headers: dict[str, str], **overrides) -> dict:
    payload = {
        "name": "Demo API",
        "description": "Test project",
        "repository_url": "https://github.com/example/demo-api",
        "repository_provider": "github",
        "default_branch": "main",
        "primary_language": "Python",
    }
    payload.update(overrides)
    response = client.post("/api/v1/projects", headers=headers, json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def test_create_get_update_project(client: TestClient, db: Session) -> None:
    headers = _auth_headers(db)
    project = _create_project(client, headers)
    assert project["health"] == "no_data"
    assert project["status"] == "active"
    assert "Bug" in project["enabled_categories"]

    got = client.get(f"/api/v1/projects/{project['id']}", headers=headers)
    assert got.status_code == 200
    assert got.json()["name"] == "Demo API"

    updated = client.patch(
        f"/api/v1/projects/{project['id']}",
        headers=headers,
        json={
            "name": "Demo API v2",
            "description": "Updated",
            "default_branch": "develop",
            "primary_language": "TypeScript",
        },
    )
    assert updated.status_code == 200
    body = updated.json()
    assert body["name"] == "Demo API v2"
    assert body["default_branch"] == "develop"
    assert body["primary_language"] == "TypeScript"

    activity = client.get(f"/api/v1/projects/{project['id']}/activity", headers=headers)
    assert activity.status_code == 200
    actions = {item["action"] for item in activity.json()["items"]}
    assert "CREATE" in actions
    assert "UPDATE" in actions


def test_archive_restore_and_filter(client: TestClient, db: Session) -> None:
    headers = _auth_headers(db)
    project = _create_project(client, headers, name="Archive Me")

    archived = client.post(f"/api/v1/projects/{project['id']}/archive", headers=headers)
    assert archived.status_code == 200
    assert archived.json()["status"] == "archived"
    assert archived.json()["archived_at"] is not None

    active = client.get("/api/v1/projects", headers=headers)
    assert active.json()["total"] == 0

    archived_list = client.get(
        "/api/v1/projects",
        headers=headers,
        params={"status": "archived"},
    )
    assert archived_list.json()["total"] == 1

    restored = client.post(f"/api/v1/projects/{project['id']}/restore", headers=headers)
    assert restored.status_code == 200
    assert restored.json()["status"] == "active"
    assert restored.json()["archived_at"] is None

    activity = client.get(f"/api/v1/projects/{project['id']}/activity", headers=headers).json()
    actions = {item["action"] for item in activity["items"]}
    assert "ARCHIVE" in actions
    assert "RESTORE" in actions


def test_delete_requires_confirmation(client: TestClient, db: Session) -> None:
    headers = _auth_headers(db)
    project = _create_project(client, headers, name="Delete Me")

    bad = client.request(
        "DELETE",
        f"/api/v1/projects/{project['id']}",
        headers=headers,
        json={"confirmation_name": "Wrong Name"},
    )
    assert bad.status_code in (400, 422)

    ok = client.request(
        "DELETE",
        f"/api/v1/projects/{project['id']}",
        headers=headers,
        json={"confirmation_name": "Delete Me"},
    )
    assert ok.status_code == 204

    missing = client.get(f"/api/v1/projects/{project['id']}", headers=headers)
    assert missing.status_code == 404


def test_search_filter_sort_pagination(client: TestClient, db: Session) -> None:
    headers = _auth_headers(db)
    _create_project(
        client,
        headers,
        name="Alpha Service",
        repository_provider="github",
        primary_language="Python",
        repository_url="https://github.com/acme/alpha",
    )
    _create_project(
        client,
        headers,
        name="Beta Gateway",
        repository_provider="azure_devops",
        primary_language="Go",
        repository_url="https://dev.azure.com/acme/beta",
    )
    _create_project(
        client,
        headers,
        name="Gamma Tools",
        repository_provider="upload",
        primary_language="Python",
        repository_url=None,
    )

    search = client.get("/api/v1/projects", headers=headers, params={"search": "github.com/acme"})
    assert search.status_code == 200
    assert search.json()["total"] == 1
    assert search.json()["items"][0]["name"] == "Alpha Service"

    by_provider = client.get(
        "/api/v1/projects",
        headers=headers,
        params={"provider": "azure_devops"},
    )
    assert by_provider.json()["total"] == 1

    by_lang = client.get(
        "/api/v1/projects",
        headers=headers,
        params={"language": "Python"},
    )
    assert by_lang.json()["total"] == 2

    sorted_asc = client.get(
        "/api/v1/projects",
        headers=headers,
        params={"sort_by": "name", "sort_dir": "asc"},
    )
    names = [item["name"] for item in sorted_asc.json()["items"]]
    assert names == sorted(names)

    page = client.get(
        "/api/v1/projects",
        headers=headers,
        params={"page": 1, "page_size": 2},
    )
    body = page.json()
    assert body["page_size"] == 2
    assert len(body["items"]) == 2
    assert body["total"] == 3
    assert body["total_pages"] == 2

    bad_sort = client.get(
        "/api/v1/projects",
        headers=headers,
        params={"sort_by": "drop_table"},
    )
    assert bad_sort.status_code in (400, 422)


def test_ownership_isolation_mutations(client: TestClient, db: Session) -> None:
    headers_a = _auth_headers(db, email="owner-a@example.com")
    headers_b = _auth_headers(db, email="owner-b@example.com")
    project = _create_project(client, headers_a, name="Private Workspace")

    assert client.get(f"/api/v1/projects/{project['id']}", headers=headers_b).status_code == 404
    assert (
        client.patch(
            f"/api/v1/projects/{project['id']}",
            headers=headers_b,
            json={"name": "Hacked"},
        ).status_code
        == 404
    )
    assert (
        client.post(
            f"/api/v1/projects/{project['id']}/archive",
            headers=headers_b,
        ).status_code
        == 404
    )
    assert (
        client.request(
            "DELETE",
            f"/api/v1/projects/{project['id']}",
            headers=headers_b,
            json={"confirmation_name": "Private Workspace"},
        ).status_code
        == 404
    )
    assert (
        client.get(
            f"/api/v1/projects/{project['id']}/findings",
            headers=headers_b,
        ).status_code
        == 404
    )


def test_health_and_start_review(client: TestClient, db: Session) -> None:
    headers = _auth_headers(db)
    project = _create_project(client, headers, name="Health Demo")
    assert project["health"] == "no_data"

    started = client.post(
        f"/api/v1/projects/{project['id']}/reviews/start",
        headers=headers,
        json={
            "categories": ["Security", "Bug", "Testing"],
            "with_sample_findings": True,
        },
    )
    assert started.status_code == 201
    review = started.json()
    assert review["status"] == "completed"
    assert len(review["findings"]) >= 1

    refreshed = client.get(f"/api/v1/projects/{project['id']}", headers=headers).json()
    assert refreshed["health"] in {"healthy", "warning", "critical"}
    assert refreshed["total_reviews"] == 1

    findings = client.get(
        f"/api/v1/projects/{project['id']}/findings",
        headers=headers,
        params={"severity": "CRITICAL"},
    )
    assert findings.status_code == 200
    assert findings.json()["total"] >= 1

    activity = client.get(f"/api/v1/projects/{project['id']}/activity", headers=headers).json()
    actions = {item["action"] for item in activity["items"]}
    assert "REVIEW_STARTED" in actions
    assert "REVIEW_COMPLETED" in actions


def test_repository_url_validation(client: TestClient, db: Session) -> None:
    headers = _auth_headers(db)
    bad = client.post(
        "/api/v1/projects",
        headers=headers,
        json={
            "name": "Bad URL",
            "repository_provider": "github",
            "default_branch": "main",
            "repository_url": "javascript:alert(1)",
        },
    )
    assert bad.status_code == 422

    http = client.post(
        "/api/v1/projects",
        headers=headers,
        json={
            "name": "HTTP URL",
            "repository_provider": "github",
            "default_branch": "main",
            "repository_url": "http://github.com/acme/x",
        },
    )
    assert http.status_code == 422


def test_zip_validation_helpers() -> None:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("src/main.py", "print('ok')\n")
    result = validate_zip_upload("sample.zip", buffer.getvalue())
    assert result.entry_count == 1

    with pytest.raises(ValidationAppError):
        validate_zip_upload("sample.txt", b"not-a-zip")

    evil = io.BytesIO()
    with zipfile.ZipFile(evil, "w") as archive:
        archive.writestr("../etc/passwd", "nope")
    with pytest.raises(ValidationAppError):
        validate_zip_upload("evil.zip", evil.getvalue())


def test_zip_upload_endpoint(client: TestClient, db: Session) -> None:
    headers = _auth_headers(db)
    project = _create_project(
        client,
        headers,
        name="Upload Demo",
        repository_provider="none",
        repository_url=None,
    )
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("README.md", "# demo\n")
    buffer.seek(0)
    response = client.post(
        f"/api/v1/projects/{project['id']}/uploads/zip",
        headers=headers,
        files={"file": ("demo.zip", buffer.getvalue(), "application/zip")},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["entry_count"] == 1
    assert "storage_key" in body
    refreshed = client.get(f"/api/v1/projects/{project['id']}", headers=headers).json()
    assert refreshed["repository_provider"] == "upload"
