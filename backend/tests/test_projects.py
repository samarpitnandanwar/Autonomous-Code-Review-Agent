"""Project and dashboard API tests."""

from __future__ import annotations

import os
import uuid
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+psycopg2://codeguardian:codeguardian@localhost:5432/codeguardian_test",
)

os.environ["JWT_SECRET"] = "test-secret-key-phase4"
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ["CORS_ORIGINS"] = "http://localhost:3000"
os.environ["FRONTEND_URL"] = "http://localhost:3000"

from app.core.config import get_settings

get_settings.cache_clear()

from app.core.config import Settings
from app.core.security import create_access_token, hash_password
from app.db.session import Base, get_db
from app.main import app
from app.models import AuthSession, Project, Review, ReviewFinding, User  # noqa: F401
from app.models.user import User as UserModel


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


def test_create_and_list_projects(client: TestClient, db: Session) -> None:
    headers = _auth_headers(db)
    create = client.post(
        "/api/v1/projects",
        headers=headers,
        json={
            "name": "Demo API",
            "description": "Test project",
            "repository_url": "github.com/example/demo-api",
            "repository_provider": "github",
            "default_branch": "main",
            "primary_language": "Python",
        },
    )
    assert create.status_code == 201
    project = create.json()
    assert project["name"] == "Demo API"
    assert project["health"] == "inactive"

    listed = client.get("/api/v1/projects", headers=headers)
    assert listed.status_code == 200
    assert listed.json()["total"] == 1
    assert listed.json()["items"][0]["id"] == project["id"]


def test_project_search_and_pagination(client: TestClient, db: Session) -> None:
    headers = _auth_headers(db)
    for name in ["Alpha Service", "Beta Gateway", "Gamma Tools"]:
        assert (
            client.post(
                "/api/v1/projects",
                headers=headers,
                json={"name": name, "repository_provider": "upload", "default_branch": "main"},
            ).status_code
            == 201
        )

    search = client.get("/api/v1/projects", headers=headers, params={"search": "Beta"})
    assert search.status_code == 200
    assert search.json()["total"] == 1
    assert search.json()["items"][0]["name"] == "Beta Gateway"

    page = client.get("/api/v1/projects", headers=headers, params={"page": 1, "page_size": 2})
    assert page.status_code == 200
    assert page.json()["page_size"] == 2
    assert len(page.json()["items"]) == 2
    assert page.json()["total"] == 3


def test_ownership_isolation(client: TestClient, db: Session) -> None:
    headers_a = _auth_headers(db, email="a@example.com")
    headers_b = _auth_headers(db, email="b@example.com")

    created = client.post(
        "/api/v1/projects",
        headers=headers_a,
        json={"name": "Private", "repository_provider": "github", "default_branch": "main"},
    )
    project_id = created.json()["id"]

    forbidden = client.get(f"/api/v1/projects/{project_id}", headers=headers_b)
    assert forbidden.status_code == 404

    listed = client.get("/api/v1/projects", headers=headers_b)
    assert listed.json()["total"] == 0


def test_dashboard_summary_and_dev_review(client: TestClient, db: Session) -> None:
    headers = _auth_headers(db)
    empty = client.get("/api/v1/dashboard/summary", headers=headers)
    assert empty.status_code == 200
    body = empty.json()
    assert body["total_projects"] == 0
    assert body["total_reviews"] == 0
    assert body["average_quality_score"] is None

    project = client.post(
        "/api/v1/projects",
        headers=headers,
        json={
            "name": "Inventory",
            "repository_provider": "upload",
            "default_branch": "main",
            "primary_language": "Python",
        },
    ).json()

    review = client.post(
        f"/api/v1/projects/{project['id']}/reviews/dev",
        headers=headers,
        json={"with_sample_findings": True},
    )
    assert review.status_code == 201
    assert review.json()["status"] == "completed"
    assert review.json()["critical_count"] >= 1
    assert len(review.json()["findings"]) >= 1

    summary = client.get("/api/v1/dashboard/summary", headers=headers).json()
    assert summary["total_projects"] == 1
    assert summary["total_reviews"] == 1
    assert summary["critical_issues"] >= 1
    assert summary["average_quality_score"] is not None
    assert len(summary["recent_projects"]) == 1
    assert len(summary["issue_distribution"]) >= 1


def test_reviews_list_and_detail(client: TestClient, db: Session) -> None:
    headers = _auth_headers(db)
    project = client.post(
        "/api/v1/projects",
        headers=headers,
        json={"name": "Reviews Demo", "repository_provider": "github", "default_branch": "main"},
    ).json()
    created = client.post(
        f"/api/v1/projects/{project['id']}/reviews/dev",
        headers=headers,
        json={"with_sample_findings": True},
    ).json()

    listed = client.get("/api/v1/reviews/recent", headers=headers)
    assert listed.status_code == 200
    assert listed.json()["total"] == 1

    detail = client.get(f"/api/v1/reviews/{created['id']}", headers=headers)
    assert detail.status_code == 200
    assert detail.json()["id"] == created["id"]
    assert len(detail.json()["findings"]) >= 1


def test_validation_rejects_bad_project(client: TestClient, db: Session) -> None:
    headers = _auth_headers(db)
    response = client.post(
        "/api/v1/projects",
        headers=headers,
        json={"name": " ", "repository_provider": "github", "default_branch": "main"},
    )
    assert response.status_code == 422
