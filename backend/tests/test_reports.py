"""Phase 9 analytics and reports tests."""

from __future__ import annotations

import os
import uuid
from collections.abc import Generator
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+psycopg2://codeguardian:codeguardian@localhost:5432/codeguardian_test",
)

os.environ["JWT_SECRET"] = "test-secret-key-phase9"
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ["CORS_ORIGINS"] = "http://localhost:3000"
os.environ["FRONTEND_URL"] = "http://localhost:3000"

from app.core.config import get_settings

get_settings.cache_clear()

from app.core.security import create_access_token, hash_password
from app.db.session import Base, get_db
from app.main import app
from app.models import (  # noqa: F401
    AuthSession,
    ChatConversation,
    ChatMessage,
    Project,
    ProjectActivity,
    Review,
    ReviewFinding,
    User,
)
from app.models.enums import FindingSeverity, ReviewStatus
from app.models.review import Review as ReviewModel
from app.models.review_finding import ReviewFinding as FindingModel
from app.models.user import User as UserModel
from app.services.analytics import resolve_date_range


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
    get_settings.cache_clear()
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


def _auth_headers(db: Session, email: str | None = None) -> tuple[dict[str, str], UserModel]:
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
    return {"Authorization": f"Bearer {token}"}, user


def _seed_review_data(db: Session, owner: UserModel) -> tuple[Project, ReviewModel]:
    project = Project(
        name="Analytics Demo",
        owner_id=owner.id,
        organization_id=_personal_org(db, owner).id,
        visibility="PRIVATE",
        repository_provider="upload",
        default_branch="main",
        primary_language="Python",
    )
    db.add(project)
    db.flush()
    now = datetime.now(UTC)
    review = ReviewModel(
        project_id=project.id,
        status=ReviewStatus.PARTIAL.value,
        branch="main",
        quality_score=7.5,
        security_score=6.0,
        reliability_score=8.0,
        performance_score=8.0,
        architecture_score=7.0,
        maintainability_score=7.5,
        testing_score=6.5,
        critical_count=1,
        high_count=2,
        medium_count=1,
        low_count=0,
        info_count=0,
        ai_analysis_available=False,
        started_at=now - timedelta(minutes=5),
        completed_at=now - timedelta(minutes=1),
        created_at=now - timedelta(minutes=6),
    )
    db.add(review)
    db.flush()
    db.add(
        FindingModel(
            review_id=review.id,
            file_path="app.py",
            line_number=10,
            severity=FindingSeverity.CRITICAL.value,
            category="Security",
            title="Hardcoded secret",
            description="Secret in source",
            source="STATIC_ANALYZER",
            confidence=0.9,
        )
    )
    db.add(
        FindingModel(
            review_id=review.id,
            file_path="service.py",
            line_number=4,
            severity=FindingSeverity.HIGH.value,
            category="Bug",
            title="Null deref",
            description="Possible null",
            source="AI_AGENT",
            confidence=0.7,
        )
    )
    failed = ReviewModel(
        project_id=project.id,
        status=ReviewStatus.FAILED.value,
        branch="main",
        created_at=now - timedelta(days=1),
        completed_at=now - timedelta(days=1),
        error_message="No upload",
    )
    db.add(failed)
    project.last_review_at = review.completed_at
    db.add(project)
    db.commit()
    db.refresh(project)
    db.refresh(review)
    return project, review


def test_resolve_date_range_presets() -> None:
    start, end, start_day, end_day = resolve_date_range(range_key="30d")
    assert start <= end
    assert (end_day - start_day).days >= 29


def test_reports_overview_and_distributions(client: TestClient, db: Session) -> None:
    headers, user = _auth_headers(db)
    _seed_review_data(db, user)

    overview = client.get("/api/v1/reports/overview?range=30d", headers=headers)
    assert overview.status_code == 200
    body = overview.json()
    assert body["summary"]["has_data"] is True
    assert body["summary"]["reviews_completed"] >= 1
    assert body["summary"]["critical_findings"] >= 1
    assert body["quality_trend"]
    assert body["severity_distribution"]
    assert body["category_distribution"]
    assert body["project_comparison"]
    assert body["source_contribution"]["static_analyzer"] >= 1
    assert body["score_breakdown"]["overall"] is not None

    assert client.get("/api/v1/reports/summary?range=7d", headers=headers).status_code == 200
    assert client.get("/api/v1/reports/quality-trend?range=30d", headers=headers).status_code == 200
    assert client.get("/api/v1/reports/review-activity?range=30d", headers=headers).status_code == 200
    assert client.get("/api/v1/reports/finding-trend?range=30d", headers=headers).status_code == 200
    assert client.get("/api/v1/reports/severity-distribution?range=30d", headers=headers).status_code == 200
    assert client.get("/api/v1/reports/category-distribution?range=30d", headers=headers).status_code == 200
    assert client.get("/api/v1/reports/project-comparison?range=30d", headers=headers).status_code == 200


def test_project_filter_and_ownership(client: TestClient, db: Session) -> None:
    headers_a, user_a = _auth_headers(db, email="a9@example.com")
    headers_b, _user_b = _auth_headers(db, email="b9@example.com")
    project, _ = _seed_review_data(db, user_a)

    ok = client.get(
        f"/api/v1/reports/overview?range=30d&project_id={project.id}",
        headers=headers_a,
    )
    assert ok.status_code == 200
    assert ok.json()["summary"]["project_id"] == str(project.id)

    denied = client.get(
        f"/api/v1/reports/overview?range=30d&project_id={project.id}",
        headers=headers_b,
    )
    assert denied.status_code == 404


def test_empty_data_state(client: TestClient, db: Session) -> None:
    headers, _ = _auth_headers(db)
    response = client.get("/api/v1/reports/overview?range=30d", headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert body["summary"]["has_data"] is False
    assert body["quality_trend"] == []
    assert body["severity_distribution"] == []


def test_csv_export(client: TestClient, db: Session) -> None:
    headers, user = _auth_headers(db)
    _seed_review_data(db, user)
    response = client.get(
        "/api/v1/reports/export.csv?dataset=project_summary&range=30d",
        headers=headers,
    )
    assert response.status_code == 200
    assert "text/csv" in response.headers["content-type"]
    assert "project_name" in response.text
    assert "Analytics Demo" in response.text


def test_invalid_custom_range(client: TestClient, db: Session) -> None:
    headers, _ = _auth_headers(db)
    response = client.get(
        "/api/v1/reports/overview?range=custom&start=2026-08-01&end=2026-07-01",
        headers=headers,
    )
    assert response.status_code in {400, 422}
