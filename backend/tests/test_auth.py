"""Backend authentication tests against PostgreSQL."""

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

os.environ["JWT_SECRET"] = "test-secret-key-phase3"
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ["CORS_ORIGINS"] = "http://localhost:3000"
os.environ["FRONTEND_URL"] = "http://localhost:3000"
os.environ["REFRESH_COOKIE_SECURE"] = "false"

from app.core.config import get_settings

get_settings.cache_clear()

from app.core.security import hash_password, verify_password
from app.db.session import Base, get_db
from app.main import app
from app.models import AuthSession, User  # noqa: F401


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


def register_payload(**overrides):
    payload = {
        "email": f"dev-{uuid.uuid4().hex[:8]}@codeguardian.ai",
        "password": "SecurePass1",
        "first_name": "Ada",
        "last_name": "Lovelace",
    }
    payload.update(overrides)
    return payload


def test_password_hashing_roundtrip() -> None:
    hashed = hash_password("SecurePass1")
    assert hashed != "SecurePass1"
    assert hashed.startswith("$argon2")
    assert verify_password("SecurePass1", hashed)
    assert not verify_password("wrong", hashed)


def test_register_success(client: TestClient) -> None:
    payload = register_payload(email="ada@codeguardian.ai")
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "ada@codeguardian.ai"
    assert "password_hash" not in data
    assert data["first_name"] == "Ada"


def test_register_duplicate_email(client: TestClient) -> None:
    payload = register_payload(email="dup@codeguardian.ai")
    assert client.post("/api/v1/auth/register", json=payload).status_code == 201
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 409
    assert "already exists" in response.json()["detail"]


def test_register_weak_password(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/register",
        json=register_payload(password="weak"),
    )
    assert response.status_code == 422


def test_login_success_and_me(client: TestClient) -> None:
    email = "login@codeguardian.ai"
    client.post("/api/v1/auth/register", json=register_payload(email=email))
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "SecurePass1"},
    )
    assert login.status_code == 200
    body = login.json()
    assert "access_token" in body
    assert "refresh_token" not in body
    assert login.cookies.get("cg_refresh")
    assert "password_hash" not in body["user"]

    me = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {body['access_token']}"},
    )
    assert me.status_code == 200
    assert me.json()["email"] == email


def test_login_failure_generic(client: TestClient) -> None:
    email = "fail@codeguardian.ai"
    client.post("/api/v1/auth/register", json=register_payload(email=email))
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "WrongPass1"},
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Email or password is incorrect."

    missing = client.post(
        "/api/v1/auth/login",
        json={"email": "missing@codeguardian.ai", "password": "WrongPass1"},
    )
    assert missing.status_code == 401
    assert missing.json()["detail"] == "Email or password is incorrect."


def test_refresh_and_logout(client: TestClient) -> None:
    email = "refresh@codeguardian.ai"
    client.post("/api/v1/auth/register", json=register_payload(email=email))
    client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "SecurePass1"},
    )
    refresh = client.post("/api/v1/auth/refresh")
    assert refresh.status_code == 200
    assert refresh.json()["access_token"]

    logout = client.post("/api/v1/auth/logout")
    assert logout.status_code == 200

    refresh_again = client.post("/api/v1/auth/refresh")
    assert refresh_again.status_code == 401


def test_logout_all_requires_auth(client: TestClient) -> None:
    email = "logoutall@codeguardian.ai"
    client.post("/api/v1/auth/register", json=register_payload(email=email))
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "SecurePass1"},
    )
    token = login.json()["access_token"]

    response = client.post(
        "/api/v1/auth/logout-all",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200

    refresh = client.post("/api/v1/auth/refresh")
    assert refresh.status_code == 401


def test_me_requires_token(client: TestClient) -> None:
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401


def test_access_token_protects_me(client: TestClient) -> None:
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer not-a-real-token"},
    )
    assert response.status_code == 401
