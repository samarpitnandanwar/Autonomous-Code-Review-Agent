#!/usr/bin/env python3
"""Seed local development data for Phase 4 dashboard testing.

Usage (from repo root):

  cd backend && source .venv/bin/activate
  export DATABASE_URL=postgresql+psycopg2://codeguardian:codeguardian@localhost:5432/codeguardian
  export JWT_SECRET=dev-secret
  python ../scripts/seed_dev.py

This script is for LOCAL DEVELOPMENT ONLY.
"""

from __future__ import annotations

import os
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND_ROOT))

os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+psycopg2://codeguardian:codeguardian@localhost:5432/codeguardian",
)
os.environ.setdefault("JWT_SECRET", "dev-secret")

from app.core.security import hash_password  # noqa: E402
from app.db.session import SessionLocal  # noqa: E402
from app.models.enums import (  # noqa: E402
    DEFAULT_REVIEW_CATEGORIES,
    FindingCategory,
    FindingSeverity,
    ProjectLifecycleStatus,
    RepositoryProvider,
    ReviewStatus,
)
from app.models.project import Project  # noqa: E402
from app.models.review import Review  # noqa: E402
from app.models.review_finding import ReviewFinding  # noqa: E402
from app.repositories.user import UserRepository  # noqa: E402


def seed() -> None:
    db = SessionLocal()
    try:
        users = UserRepository(db)
        email = "developer@codeguardian.ai"
        user = users.get_by_email(email)
        if user is None:
            user = users.create(
                email=email,
                password_hash=hash_password("SecurePass1"),
                first_name="Ada",
                last_name="Lovelace",
            )
            print(f"Created user {email} / SecurePass1")
        else:
            print(f"Using existing user {email}")

        existing = db.query(Project).filter(Project.owner_id == user.id).all()
        for project in existing:
            db.delete(project)
        db.flush()

        now = datetime.now(UTC)
        specs = [
            (
                "CodeGuardian API",
                "Core FastAPI service",
                "github.com/example/codeguardian-api",
                RepositoryProvider.GITHUB,
                "C#",
                9.2,
                [
                    (FindingSeverity.CRITICAL, FindingCategory.SECURITY, "SQL injection risk", "OrdersController.cs", 142),
                    (FindingSeverity.LOW, FindingCategory.QUALITY, "Complex method", "Billing.cs", 210),
                ],
            ),
            (
                "Payment Gateway",
                "Checkout and fraud checks",
                "github.com/example/payment-gateway",
                RepositoryProvider.GITHUB,
                "TypeScript",
                7.4,
                [
                    (FindingSeverity.HIGH, FindingCategory.PERFORMANCE, "N+1 query", "OrderService.ts", 88),
                    (FindingSeverity.MEDIUM, FindingCategory.BUG, "Null dereference", "wallet.ts", 54),
                    (FindingSeverity.HIGH, FindingCategory.SECURITY, "Weak token TTL", "auth.ts", 33),
                ],
            ),
            (
                "Inventory Service",
                "Uploaded ZIP workspace",
                None,
                RepositoryProvider.UPLOAD,
                "Python",
                8.6,
                [
                    (FindingSeverity.INFO, FindingCategory.DOCUMENTATION, "Missing module docs", "inventory/api.py", 12),
                    (FindingSeverity.MEDIUM, FindingCategory.ARCHITECTURE, "Circular dependency", "services/stock.py", 77),
                ],
            ),
        ]

        for index, (name, description, repo, provider, language, score, findings) in enumerate(specs):
            project = Project(
                name=name,
                description=description,
                repository_url=repo,
                repository_provider=provider.value,
                default_branch="main",
                primary_language=language,
                owner_id=user.id,
                status=ProjectLifecycleStatus.ACTIVE.value,
                last_review_at=now - timedelta(hours=2 * (index + 1)),
                default_severity=FindingSeverity.INFO.value,
                enabled_categories=list(DEFAULT_REVIEW_CATEGORIES),
            )
            db.add(project)
            db.flush()

            counts = {severity.value: 0 for severity in FindingSeverity}
            for severity, *_rest in findings:
                counts[severity.value] += 1

            review = Review(
                project_id=project.id,
                status=ReviewStatus.COMPLETED.value,
                branch="main",
                quality_score=score,
                critical_count=counts[FindingSeverity.CRITICAL.value],
                high_count=counts[FindingSeverity.HIGH.value],
                medium_count=counts[FindingSeverity.MEDIUM.value],
                low_count=counts[FindingSeverity.LOW.value],
                info_count=counts[FindingSeverity.INFO.value],
                started_at=now - timedelta(hours=2 * (index + 1), minutes=5),
                completed_at=now - timedelta(hours=2 * (index + 1)),
                created_at=now - timedelta(hours=2 * (index + 1)),
            )
            db.add(review)
            db.flush()

            for severity, category, title, path, line in findings:
                db.add(
                    ReviewFinding(
                        review_id=review.id,
                        file_path=path,
                        line_number=line,
                        end_line=line,
                        severity=severity.value,
                        category=category.value,
                        title=title,
                        description=f"{title} in {path}",
                    )
                )

            older = Review(
                project_id=project.id,
                status=ReviewStatus.COMPLETED.value,
                branch="main",
                quality_score=max(5.0, score - 0.8),
                critical_count=0,
                high_count=1,
                medium_count=1,
                low_count=0,
                info_count=0,
                started_at=now - timedelta(days=3, hours=index),
                completed_at=now - timedelta(days=3, hours=index),
                created_at=now - timedelta(days=3, hours=index),
            )
            db.add(older)

        db.commit()
        print("Seeded 3 projects with reviews and findings.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
