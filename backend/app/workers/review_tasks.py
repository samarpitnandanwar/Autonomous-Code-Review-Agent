"""Celery tasks for autonomous reviews."""

from __future__ import annotations

from app.core.logging import get_logger
from app.review_engine.pipeline import run_review_pipeline
from app.workers.celery_app import celery_app

logger = get_logger(__name__)


@celery_app.task(name="reviews.run_review", bind=True, max_retries=0)
def run_review_task(self, review_id: str) -> dict[str, str]:
    logger.info("review_job_received review_id=%s task_id=%s", review_id, self.request.id)
    run_review_pipeline(review_id)
    return {"review_id": review_id, "status": "processed"}
