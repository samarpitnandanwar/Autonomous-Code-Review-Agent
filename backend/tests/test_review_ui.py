"""Phase 7 review source storage and UI API tests."""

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

os.environ["JWT_SECRET"] = "test-secret-key-phase7"
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ["CORS_ORIGINS"] = "http://localhost:3000"
os.environ["FRONTEND_URL"] = "http://localhost:3000"
os.environ["UPLOAD_STORAGE_PATH"] = "/tmp/codeguardian-test-uploads-phase7"
os.environ["REVIEW_INLINE"] = "true"
os.environ["AI_SERVICE_URL"] = "http://127.0.0.1:9"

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
from app.services.review_source import (
    ReviewSourceStorage,
    sanitize_review_relative_path,
)
from app.storage import LocalStorageBackend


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


def _start_partial_review(client: TestClient, db: Session) -> tuple[dict, dict]:
    headers = _auth_headers(db)
    project = client.post(
        "/api/v1/projects",
        headers=headers,
        json={
            "name": "Phase7 Review",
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
    return headers, started.json()


def test_sanitize_rejects_traversal() -> None:
    with pytest.raises(Exception):
        sanitize_review_relative_path("../etc/passwd")
    with pytest.raises(Exception):
        sanitize_review_relative_path("%2e%2e/%2e%2e/secret")
    with pytest.raises(Exception):
        sanitize_review_relative_path("/absolute/path.py")
    assert sanitize_review_relative_path("src/app.py") == "src/app.py"


def test_source_storage_roundtrip(tmp_path: Path) -> None:
    storage = LocalStorageBackend(root=tmp_path / "store")
    store = ReviewSourceStorage(storage=storage)
    project_id = str(uuid.uuid4())
    review_id = str(uuid.uuid4())
    store.save_file(project_id, review_id, "app.py", b"print('hi')\n")
    assert store.exists(project_id, review_id, "app.py")
    assert store.get_file(project_id, review_id, "app.py") == b"print('hi')\n"
    store.delete_review_source(project_id, review_id)
    assert not store.exists(project_id, review_id, "app.py")


def test_review_file_api_and_snapshot(client: TestClient, db: Session) -> None:
    headers, review = _start_partial_review(client, db)
    assert review["status"] == "partial"
    assert review["ai_analysis_available"] is False
    assert review["findings_count"] >= 1

    detail = client.get(f"/api/v1/reviews/{review['id']}", headers=headers)
    assert detail.status_code == 200
    body = detail.json()
    assert body["source_file_count"] >= 1
    assert body["quality_score"] is not None

    files = client.get(f"/api/v1/reviews/{review['id']}/files", headers=headers)
    assert files.status_code == 200
    file_list = files.json()["files"]
    assert file_list
    path = file_list[0]["path"]

    content = client.get(f"/api/v1/reviews/{review['id']}/files/{path}", headers=headers)
    assert content.status_code == 200
    payload = content.json()
    assert payload["path"] == path
    assert "print" in payload["content"] or "def" in payload["content"] or len(payload["content"]) > 0


def test_path_traversal_rejected(client: TestClient, db: Session) -> None:
    headers, review = _start_partial_review(client, db)
    for evil in ("../secrets.txt", "..%2Fsecrets.txt", "%2e%2e/etc/passwd"):
        response = client.get(
            f"/api/v1/reviews/{review['id']}/files/{evil}",
            headers=headers,
        )
        assert response.status_code in {400, 404, 422}


def test_invalid_file_path(client: TestClient, db: Session) -> None:
    headers, review = _start_partial_review(client, db)
    response = client.get(
        f"/api/v1/reviews/{review['id']}/files/does-not-exist.py",
        headers=headers,
    )
    assert response.status_code == 404


def test_unauthorized_review_file_access(client: TestClient, db: Session) -> None:
    headers_a, review = _start_partial_review(client, db)
    headers_b = _auth_headers(db, email="other7@example.com")
    assert (
        client.get(f"/api/v1/reviews/{review['id']}", headers=headers_b).status_code
        == 404
    )
    files = client.get(f"/api/v1/reviews/{review['id']}/files", headers=headers_a)
    path = files.json()["files"][0]["path"]
    assert (
        client.get(
            f"/api/v1/reviews/{review['id']}/files/{path}",
            headers=headers_b,
        ).status_code
        == 404
    )


def test_failed_review_friendly_error(client: TestClient, db: Session) -> None:
    headers = _auth_headers(db)
    project = client.post(
        "/api/v1/projects",
        headers=headers,
        json={"name": "Fail", "repository_provider": "upload", "default_branch": "main"},
    ).json()
    started = client.post(
        f"/api/v1/projects/{project['id']}/reviews/start",
        headers=headers,
        json={},
    )
    assert started.status_code == 201
    body = started.json()
    assert body["status"] == "failed"
    assert body["error_message"]
    assert "Traceback" not in (body["error_message"] or "")
