"""Phase 12 organizations, teams, invitations, and RBAC tests."""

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

os.environ["JWT_SECRET"] = "test-secret-key-phase12"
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
    Organization,
    OrganizationInvitation,
    OrganizationMembership,
    Project,
    ProjectMember,
    Review,
    ReviewFinding,
    Team,
    TeamMembership,
    TeamProjectAccess,
    User,
)
from app.models.enums import OrganizationRole, ProjectRole, ProjectVisibility
from app.models.user import User as UserModel
from app.services.organization import OrganizationService, hash_invitation_token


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
    def _override() -> Session:
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = _override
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
    db.flush()
    OrganizationService(db).ensure_personal_organization(user)
    db.commit()
    db.refresh(user)
    token = create_access_token(subject=user.id, settings=get_settings())
    return {"Authorization": f"Bearer {token}"}, user


def test_create_organization_makes_creator_owner(client: TestClient, db: Session) -> None:
    headers, user = _auth_headers(db)
    response = client.post(
        "/api/v1/organizations",
        headers=headers,
        json={"name": "Acme Engineering", "slug": "acme-eng"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Acme Engineering"
    assert body["role"] == "OWNER"
    assert body["slug"] == "acme-eng"

    listed = client.get("/api/v1/organizations", headers=headers)
    assert listed.status_code == 200
    names = {item["name"] for item in listed.json()}
    assert "Acme Engineering" in names
    assert any("Workspace" in name for name in names)


def test_cross_tenant_organization_isolation(client: TestClient, db: Session) -> None:
    headers_a, user_a = _auth_headers(db, email="a@example.com")
    headers_b, user_b = _auth_headers(db, email="b@example.com")

    org_a = client.post(
        "/api/v1/organizations",
        headers=headers_a,
        json={"name": "Org A", "slug": "org-a"},
    ).json()
    org_b = client.post(
        "/api/v1/organizations",
        headers=headers_b,
        json={"name": "Org B", "slug": "org-b"},
    ).json()

    forbidden = client.get(f"/api/v1/organizations/{org_b['id']}", headers=headers_a)
    assert forbidden.status_code == 404

    # Create project in org B as owner B
    project = client.post(
        "/api/v1/projects",
        headers=headers_b,
        json={
            "name": "Secret Project",
            "organization_id": org_b["id"],
            "visibility": "PRIVATE",
        },
    )
    assert project.status_code == 201
    project_id = project.json()["id"]

    assert client.get(f"/api/v1/projects/{project_id}", headers=headers_a).status_code == 404

    # Start review as B, then A cannot see it
    review = client.post(
        f"/api/v1/projects/{project_id}/reviews/start",
        headers=headers_b,
        json={"with_sample_findings": True},
    )
    # May be queued asynchronously — accept 201/200
    assert review.status_code in {200, 201}
    review_id = review.json()["id"]
    assert client.get(f"/api/v1/reviews/{review_id}", headers=headers_a).status_code == 404

    assert (
        client.get(f"/api/v1/organizations/{org_b['id']}/activity", headers=headers_a).status_code
        == 404
    )
    assert (
        client.get(f"/api/v1/organizations/{org_b['id']}/dashboard", headers=headers_a).status_code
        == 404
    )


def test_invitation_flow_and_security(client: TestClient, db: Session) -> None:
    headers_owner, owner = _auth_headers(db, email="owner@example.com")
    headers_member, member = _auth_headers(db, email="member@example.com")

    org = client.post(
        "/api/v1/organizations",
        headers=headers_owner,
        json={"name": "Invite Co", "slug": "invite-co"},
    ).json()

    # Unauthorized invitation creation
    denied = client.post(
        f"/api/v1/organizations/{org['id']}/invitations",
        headers=headers_member,
        json={"email": "member@example.com", "role": "MEMBER"},
    )
    assert denied.status_code == 404

    invite = client.post(
        f"/api/v1/organizations/{org['id']}/invitations",
        headers=headers_owner,
        json={"email": "member@example.com", "role": "MEMBER"},
    )
    assert invite.status_code == 201
    token = invite.json()["accept_token"]
    assert token
    assert "token_hash" not in invite.json()

    # Wrong user email
    headers_other, _ = _auth_headers(db, email="other@example.com")
    mismatch = client.post(f"/api/v1/invitations/{token}/accept", headers=headers_other)
    assert mismatch.status_code == 422

    accepted = client.post(f"/api/v1/invitations/{token}/accept", headers=headers_member)
    assert accepted.status_code == 200
    assert accepted.json()["membership"]["role"] == "MEMBER"

    # Reuse — token is invalidated (single-use); treat as not found or validation error
    reused = client.post(f"/api/v1/invitations/{token}/accept", headers=headers_member)
    assert reused.status_code in {404, 422}

    # Invalid token
    assert client.post("/api/v1/invitations/not-a-real-token-value/accept", headers=headers_member).status_code in {
        404,
        422,
    }


def test_final_owner_protection(client: TestClient, db: Session) -> None:
    headers, user = _auth_headers(db)
    org = client.post(
        "/api/v1/organizations",
        headers=headers,
        json={"name": "Solo Org", "slug": "solo-org"},
    ).json()

    # Invite and accept second owner candidate as admin first
    headers2, user2 = _auth_headers(db, email="second@example.com")
    invite = client.post(
        f"/api/v1/organizations/{org['id']}/invitations",
        headers=headers,
        json={"email": "second@example.com", "role": "ADMIN"},
    ).json()
    client.post(f"/api/v1/invitations/{invite['accept_token']}/accept", headers=headers2)

    # Cannot demote final owner
    demote = client.patch(
        f"/api/v1/organizations/{org['id']}/members/{user.id}",
        headers=headers,
        json={"role": "ADMIN"},
    )
    assert demote.status_code == 422

    # Transfer then demote/remove allowed path
    transferred = client.post(
        f"/api/v1/organizations/{org['id']}/transfer-ownership",
        headers=headers,
        json={"new_owner_user_id": str(user2.id)},
    )
    assert transferred.status_code == 200
    assert transferred.json()["role"] == "OWNER"


def test_team_project_access_and_roles(client: TestClient, db: Session) -> None:
    headers_owner, owner = _auth_headers(db, email="owner2@example.com")
    headers_member, member = _auth_headers(db, email="dev@example.com")

    org = client.post(
        "/api/v1/organizations",
        headers=headers_owner,
        json={"name": "Team Org", "slug": "team-org"},
    ).json()
    invite = client.post(
        f"/api/v1/organizations/{org['id']}/invitations",
        headers=headers_owner,
        json={"email": "dev@example.com", "role": "MEMBER"},
    ).json()
    client.post(f"/api/v1/invitations/{invite['accept_token']}/accept", headers=headers_member)

    team = client.post(
        f"/api/v1/organizations/{org['id']}/teams",
        headers=headers_owner,
        json={"name": "Backend", "slug": "backend"},
    ).json()
    client.post(
        f"/api/v1/organizations/{org['id']}/teams/{team['id']}/members",
        headers=headers_owner,
        json={"user_id": str(member.id)},
    )

    project = client.post(
        "/api/v1/projects",
        headers=headers_owner,
        json={
            "name": "API Service",
            "organization_id": org["id"],
            "visibility": "PRIVATE",
        },
    ).json()

    # Member cannot see private project yet
    assert client.get(f"/api/v1/projects/{project['id']}", headers=headers_member).status_code == 404

    # Grant team reviewer access
    access = client.put(
        f"/api/v1/projects/{project['id']}/access",
        headers=headers_owner,
        json={
            "visibility": "PRIVATE",
            "teams": [
                {
                    "team_id": team["id"],
                    "team_name": "Backend",
                    "role": "PROJECT_REVIEWER",
                }
            ],
            "members": [],
        },
    )
    assert access.status_code == 200

    assert client.get(f"/api/v1/projects/{project['id']}", headers=headers_member).status_code == 200

    # Reviewer can start review
    started = client.post(
        f"/api/v1/projects/{project['id']}/reviews/start",
        headers=headers_member,
        json={},
    )
    assert started.status_code in {200, 201}

    # Reviewer cannot modify project access
    denied_access = client.put(
        f"/api/v1/projects/{project['id']}/access",
        headers=headers_member,
        json={"visibility": "ORGANIZATION", "teams": [], "members": []},
    )
    assert denied_access.status_code == 404

    # Member cannot modify org settings
    denied_settings = client.patch(
        f"/api/v1/organizations/{org['id']}",
        headers=headers_member,
        json={"description": "hacked"},
    )
    assert denied_settings.status_code == 404

    # Remove from team → lose access
    client.delete(
        f"/api/v1/organizations/{org['id']}/teams/{team['id']}/members/{member.id}",
        headers=headers_owner,
    )
    assert client.get(f"/api/v1/projects/{project['id']}", headers=headers_member).status_code == 404


def test_project_viewer_cannot_start_review(client: TestClient, db: Session) -> None:
    headers_owner, owner = _auth_headers(db, email="own3@example.com")
    headers_viewer, viewer = _auth_headers(db, email="view@example.com")
    org = client.post(
        "/api/v1/organizations",
        headers=headers_owner,
        json={"name": "View Org", "slug": "view-org"},
    ).json()
    invite = client.post(
        f"/api/v1/organizations/{org['id']}/invitations",
        headers=headers_owner,
        json={"email": "view@example.com", "role": "MEMBER"},
    ).json()
    client.post(f"/api/v1/invitations/{invite['accept_token']}/accept", headers=headers_viewer)

    project = client.post(
        "/api/v1/projects",
        headers=headers_owner,
        json={"name": "Docs", "organization_id": org["id"], "visibility": "PRIVATE"},
    ).json()
    client.put(
        f"/api/v1/projects/{project['id']}/access",
        headers=headers_owner,
        json={
            "visibility": "PRIVATE",
            "teams": [],
            "members": [
                {
                    "user_id": str(viewer.id),
                    "email": "view@example.com",
                    "full_name": "Test User",
                    "role": "PROJECT_VIEWER",
                }
            ],
        },
    )
    assert client.get(f"/api/v1/projects/{project['id']}", headers=headers_viewer).status_code == 200
    assert (
        client.post(
            f"/api/v1/projects/{project['id']}/reviews/start",
            headers=headers_viewer,
            json={},
        ).status_code
        == 404
    )


def test_organization_visibility_grants_view(client: TestClient, db: Session) -> None:
    headers_owner, _ = _auth_headers(db, email="own4@example.com")
    headers_member, _ = _auth_headers(db, email="mem4@example.com")
    org = client.post(
        "/api/v1/organizations",
        headers=headers_owner,
        json={"name": "Open Org", "slug": "open-org"},
    ).json()
    invite = client.post(
        f"/api/v1/organizations/{org['id']}/invitations",
        headers=headers_owner,
        json={"email": "mem4@example.com", "role": "MEMBER"},
    ).json()
    client.post(f"/api/v1/invitations/{invite['accept_token']}/accept", headers=headers_member)
    project = client.post(
        "/api/v1/projects",
        headers=headers_owner,
        json={
            "name": "Shared",
            "organization_id": org["id"],
            "visibility": "ORGANIZATION",
        },
    ).json()
    assert client.get(f"/api/v1/projects/{project['id']}", headers=headers_member).status_code == 200


def test_do_not_trust_client_organization_id(client: TestClient, db: Session) -> None:
    headers_a, _ = _auth_headers(db, email="trust-a@example.com")
    headers_b, _ = _auth_headers(db, email="trust-b@example.com")
    org_b = client.post(
        "/api/v1/organizations",
        headers=headers_b,
        json={"name": "B Corp", "slug": "b-corp"},
    ).json()
    # A attempts to create a project inside B's org
    stolen = client.post(
        "/api/v1/projects",
        headers=headers_a,
        json={"name": "Stolen", "organization_id": org_b["id"]},
    )
    assert stolen.status_code == 404


def test_invitation_token_stored_hashed(client: TestClient, db: Session) -> None:
    headers, _ = _auth_headers(db, email="hash@example.com")
    org = client.post(
        "/api/v1/organizations",
        headers=headers,
        json={"name": "Hash Org", "slug": "hash-org"},
    ).json()
    invite = client.post(
        f"/api/v1/organizations/{org['id']}/invitations",
        headers=headers,
        json={"email": "newhire@example.com", "role": "MEMBER"},
    ).json()
    raw = invite["accept_token"]
    row = db.get(OrganizationInvitation, invite["id"])
    assert row is not None
    assert row.token_hash == hash_invitation_token(raw)
    assert row.token_hash != raw
