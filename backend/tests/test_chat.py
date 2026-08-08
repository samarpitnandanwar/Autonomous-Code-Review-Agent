"""Phase 8 chat API tests with mocked AI service."""

from __future__ import annotations

import os
import uuid
from collections.abc import Generator
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+psycopg2://codeguardian:codeguardian@localhost:5432/codeguardian_test",
)

os.environ["JWT_SECRET"] = "test-secret-key-phase8"
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ["CORS_ORIGINS"] = "http://localhost:3000"
os.environ["FRONTEND_URL"] = "http://localhost:3000"
os.environ["UPLOAD_STORAGE_PATH"] = "/tmp/codeguardian-test-uploads-phase8"
os.environ["REVIEW_INLINE"] = "true"
os.environ["CHAT_RATE_LIMIT_PER_MINUTE"] = "100"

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


def _create_project(client: TestClient, headers: dict[str, str], name: str = "Chat Project") -> dict:
    return client.post(
        "/api/v1/projects",
        headers=headers,
        json={
            "name": name,
            "repository_provider": "upload",
            "default_branch": "main",
            "primary_language": "Python",
        },
    ).json()


def test_create_list_get_delete_conversation(client: TestClient, db: Session) -> None:
    headers = _auth_headers(db)
    project = _create_project(client, headers)
    created = client.post(
        "/api/v1/chat/conversations",
        headers=headers,
        json={"project_id": project["id"], "title": "Security review"},
    )
    assert created.status_code == 201
    body = created.json()
    assert body["project_id"] == project["id"]
    assert body["title"] == "Security review"

    listed = client.get("/api/v1/chat/conversations", headers=headers)
    assert listed.status_code == 200
    assert listed.json()["total"] == 1

    detail = client.get(f"/api/v1/chat/conversations/{body['id']}", headers=headers)
    assert detail.status_code == 200
    assert detail.json()["messages"] == []

    deleted = client.delete(f"/api/v1/chat/conversations/{body['id']}", headers=headers)
    assert deleted.status_code == 204
    assert (
        client.get(f"/api/v1/chat/conversations/{body['id']}", headers=headers).status_code
        == 404
    )


def test_conversation_ownership_isolation(client: TestClient, db: Session) -> None:
    headers_a = _auth_headers(db, email="a8@example.com")
    headers_b = _auth_headers(db, email="b8@example.com")
    project = _create_project(client, headers_a)
    created = client.post(
        "/api/v1/chat/conversations",
        headers=headers_a,
        json={"project_id": project["id"]},
    ).json()
    assert (
        client.get(f"/api/v1/chat/conversations/{created['id']}", headers=headers_b).status_code
        == 404
    )
    assert (
        client.post(
            f"/api/v1/chat/conversations/{created['id']}/messages",
            headers=headers_b,
            json={"content": "hello"},
        ).status_code
        == 404
    )


def test_unauthorized_project_context(client: TestClient, db: Session) -> None:
    headers_a = _auth_headers(db, email="owner8@example.com")
    headers_b = _auth_headers(db, email="intruder8@example.com")
    project = _create_project(client, headers_a)
    response = client.post(
        "/api/v1/chat/conversations",
        headers=headers_b,
        json={"project_id": project["id"]},
    )
    assert response.status_code == 404


def test_send_message_with_mocked_ai(client: TestClient, db: Session) -> None:
    headers = _auth_headers(db)
    project = _create_project(client, headers)
    conversation = client.post(
        "/api/v1/chat/conversations",
        headers=headers,
        json={"project_id": project["id"]},
    ).json()

    with patch(
        "app.services.chat.call_ai_chat",
        return_value=(True, "This finding indicates a hardcoded secret.", None),
    ):
        response = client.post(
            f"/api/v1/chat/conversations/{conversation['id']}/messages",
            headers=headers,
            json={"content": "Explain this finding."},
        )
    assert response.status_code == 201
    payload = response.json()
    assert payload["ai_available"] is True
    assert payload["user_message"]["role"] == "USER"
    assert payload["assistant_message"]["role"] == "ASSISTANT"
    assert "hardcoded" in payload["assistant_message"]["content"].lower()

    messages = client.get(
        f"/api/v1/chat/conversations/{conversation['id']}/messages",
        headers=headers,
    )
    assert messages.status_code == 200
    assert messages.json()["total"] == 2


def test_ai_failure_persists_safe_message(client: TestClient, db: Session) -> None:
    headers = _auth_headers(db)
    conversation = client.post(
        "/api/v1/chat/conversations",
        headers=headers,
        json={},
    ).json()
    with patch(
        "app.services.chat.call_ai_chat",
        return_value=(False, None, "AI assistance is currently unavailable."),
    ):
        response = client.post(
            f"/api/v1/chat/conversations/{conversation['id']}/messages",
            headers=headers,
            json={"content": "What is wrong with this project?"},
        )
    assert response.status_code == 201
    body = response.json()
    assert body["ai_available"] is False
    assert body["user_message"]["content"]
    assert "unavailable" in (body["assistant_message"]["content"] or "").lower()


def test_message_length_limit(client: TestClient, db: Session) -> None:
    headers = _auth_headers(db)
    conversation = client.post(
        "/api/v1/chat/conversations",
        headers=headers,
        json={},
    ).json()
    response = client.post(
        f"/api/v1/chat/conversations/{conversation['id']}/messages",
        headers=headers,
        json={"content": "x" * 5000},
    )
    assert response.status_code == 422


def test_empty_message_rejected(client: TestClient, db: Session) -> None:
    headers = _auth_headers(db)
    conversation = client.post(
        "/api/v1/chat/conversations",
        headers=headers,
        json={},
    ).json()
    response = client.post(
        f"/api/v1/chat/conversations/{conversation['id']}/messages",
        headers=headers,
        json={"content": "   "},
    )
    assert response.status_code == 422
