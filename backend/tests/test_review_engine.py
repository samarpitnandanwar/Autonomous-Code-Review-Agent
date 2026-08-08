"""Phase 6 review engine unit and API tests."""

from __future__ import annotations

import io
import os
import uuid
import zipfile
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+psycopg2://codeguardian:codeguardian@localhost:5432/codeguardian_test",
)

os.environ["JWT_SECRET"] = "test-secret-key-phase6"
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ["CORS_ORIGINS"] = "http://localhost:3000"
os.environ["FRONTEND_URL"] = "http://localhost:3000"
os.environ["UPLOAD_STORAGE_PATH"] = "/tmp/codeguardian-test-uploads-phase6"
os.environ["REVIEW_INLINE"] = "true"
os.environ["AI_SERVICE_URL"] = "http://127.0.0.1:9"  # force AI unavailable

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
from app.review_engine.chunking import build_ai_chunks
from app.review_engine.discovery import discover_files
from app.review_engine.findings import NormalizedFinding, deduplicate_findings, prioritize_findings
from app.review_engine.languages import detect_language, summarize_languages
from app.review_engine.scoring import calculate_quality_scores
from app.review_engine.static_analysis import HeuristicPatternAnalyzer
from app.review_engine.workspace import create_workspace_from_storage_key
from app.services.zip_validation import validate_zip_upload
from app.storage import LocalStorageBackend, build_upload_key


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
FIXTURES = Path(__file__).parent / "fixtures" / "repos"


@pytest.fixture(autouse=True)
def setup_database() -> Generator[None, None, None]:
    os.environ["REVIEW_INLINE"] = "true"
    os.environ["REVIEW_SYNC_FALLBACK"] = "true"
    get_settings.cache_clear()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)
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


def _zip_bytes(root: Path) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for path in root.rglob("*"):
            if path.is_file():
                archive.write(path, arcname=str(path.relative_to(root)))
    return buffer.getvalue()


def test_language_detection_and_discovery() -> None:
    files = discover_files(FIXTURES / "python_sample")
    assert any(item.relative_path.endswith("app.py") for item in files)
    assert detect_language("app.py") == "Python"
    assert detect_language("service.ts") == "TypeScript"
    summary = summarize_languages(files)
    assert summary and summary[0].language == "Python"


def test_ignore_rules_skip_node_modules(tmp_path: Path) -> None:
    (tmp_path / "node_modules" / "x").mkdir(parents=True)
    (tmp_path / "node_modules" / "x" / "index.js").write_text("1")
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.py").write_text("print('ok')\n")
    files = discover_files(tmp_path)
    assert len(files) == 1
    assert files[0].relative_path == "src/main.py"


def test_chunking_preserves_line_numbers() -> None:
    files = discover_files(FIXTURES / "python_sample")
    chunks = build_ai_chunks(files)
    assert chunks
    assert chunks[0].start_line >= 1
    assert chunks[0].end_line >= chunks[0].start_line


def test_dedupe_and_scoring() -> None:
    findings = [
        NormalizedFinding(
            file_path="a.py",
            line_number=1,
            end_line=1,
            severity="CRITICAL",
            category="Security",
            rule_id="S1",
            title="Secret",
            description="x",
            confidence=0.9,
        ),
        NormalizedFinding(
            file_path="a.py",
            line_number=1,
            end_line=1,
            severity="CRITICAL",
            category="Security",
            rule_id="S1",
            title="Secret",
            description="dup",
            confidence=0.8,
        ),
        NormalizedFinding(
            file_path="b.py",
            line_number=2,
            end_line=2,
            severity="LOW",
            category="Quality",
            rule_id="Q1",
            title="Todo",
            description="y",
            confidence=0.5,
        ),
    ]
    unique = deduplicate_findings(findings)
    assert len(unique) == 2
    ranked = prioritize_findings(unique)
    assert ranked[0].severity == "CRITICAL"
    scores = calculate_quality_scores(unique)
    assert 0 <= scores.overall_score <= 10
    assert scores.security_score < 10


def test_heuristic_analyzer_finds_issues() -> None:
    files = discover_files(FIXTURES / "python_sample")
    findings = HeuristicPatternAnalyzer().analyze(files, FIXTURES / "python_sample")
    assert any(item.rule_id == "SEC001" for item in findings)


def test_zip_extract_rejects_traversal(tmp_path: Path) -> None:
    storage = LocalStorageBackend(root=tmp_path / "store")
    evil = io.BytesIO()
    with zipfile.ZipFile(evil, "w") as archive:
        archive.writestr("../evil.py", "print('no')\n")
    key = build_upload_key(str(uuid.uuid4()), "evil.zip")
    storage.upload(key, io.BytesIO(evil.getvalue()))
    with pytest.raises(Exception):
        create_workspace_from_storage_key(key)


def test_start_review_pipeline_partial_without_ai(client: TestClient, db: Session) -> None:
    headers = _auth_headers(db)
    project = client.post(
        "/api/v1/projects",
        headers=headers,
        json={
            "name": "Upload Review",
            "repository_provider": "upload",
            "default_branch": "main",
            "primary_language": "Python",
        },
    ).json()

    payload = _zip_bytes(FIXTURES / "python_sample")
    upload = client.post(
        f"/api/v1/projects/{project['id']}/uploads/zip",
        headers=headers,
        files={"file": ("python.zip", payload, "application/zip")},
    )
    assert upload.status_code == 201

    started = client.post(
        f"/api/v1/projects/{project['id']}/reviews/start",
        headers=headers,
        json={"categories": ["Security", "Bug", "Quality"]},
    )
    assert started.status_code == 201
    body = started.json()
    assert body["status"] in {"partial", "completed", "failed"}
    # AI forced unavailable → partial with static findings
    assert body["status"] == "partial"
    assert body["ai_analysis_available"] is False
    assert body["findings_count"] >= 1
    assert body["quality_score"] is not None

    detail = client.get(f"/api/v1/reviews/{body['id']}", headers=headers)
    assert detail.status_code == 200
    assert len(detail.json()["findings"]) >= 1


def test_start_review_fails_without_upload(client: TestClient, db: Session) -> None:
    headers = _auth_headers(db)
    project = client.post(
        "/api/v1/projects",
        headers=headers,
        json={
            "name": "No Source",
            "repository_provider": "upload",
            "default_branch": "main",
        },
    ).json()
    started = client.post(
        f"/api/v1/projects/{project['id']}/reviews/start",
        headers=headers,
        json={},
    )
    assert started.status_code == 201
    assert started.json()["status"] == "failed"
    assert started.json()["error_message"]


def test_cancel_review(client: TestClient, db: Session, monkeypatch: pytest.MonkeyPatch) -> None:
    headers = _auth_headers(db)
    # Force queued without executing pipeline immediately by disabling inline.
    monkeypatch.setenv("REVIEW_INLINE", "false")
    monkeypatch.setenv("REVIEW_SYNC_FALLBACK", "false")
    get_settings.cache_clear()

    project = client.post(
        "/api/v1/projects",
        headers=headers,
        json={"name": "Cancel Me", "repository_provider": "upload", "default_branch": "main"},
    ).json()

    # Create queued review directly via service to avoid celery.
    from app.models.enums import ReviewStatus
    from app.models.review import Review

    user = db.query(UserModel).filter(UserModel.email.isnot(None)).first()
    review = Review(
        project_id=uuid.UUID(project["id"]),
        status=ReviewStatus.QUEUED.value,
        branch="main",
        progress_message="Queued",
    )
    db.add(review)
    db.commit()
    db.refresh(review)

    cancelled = client.post(
        f"/api/v1/reviews/{review.id}/cancel",
        headers=headers,
    )
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"
    get_settings.cache_clear()


def test_review_ownership_isolation(client: TestClient, db: Session) -> None:
    headers_a = _auth_headers(db, email="a6@example.com")
    headers_b = _auth_headers(db, email="b6@example.com")
    project = client.post(
        "/api/v1/projects",
        headers=headers_a,
        json={"name": "Private", "repository_provider": "upload", "default_branch": "main"},
    ).json()
    review = client.post(
        f"/api/v1/projects/{project['id']}/reviews/dev",
        headers=headers_a,
        json={"with_sample_findings": True},
    ).json()
    assert client.get(f"/api/v1/reviews/{review['id']}", headers=headers_b).status_code == 404
