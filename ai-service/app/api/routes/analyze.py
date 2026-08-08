"""AI analysis routes."""

from fastapi import APIRouter, Depends

from app.agents.coordinator import AICoordinator
from app.api.dependencies.auth import require_ai_service_token
from app.core.config import get_settings
from app.core.logging import get_logger
from app.schemas.analyze import AnalyzeRequest, AnalyzeResponse

router = APIRouter(prefix="/api/v1", tags=["analyze"])
logger = get_logger(__name__)


@router.post("/analyze", response_model=AnalyzeResponse)
def analyze(
    payload: AnalyzeRequest,
    _: None = Depends(require_ai_service_token),
) -> AnalyzeResponse:
    settings = get_settings()
    logger.info(
        "ai_request_started review_id=%s project_id=%s chunks=%s",
        payload.review_id,
        payload.project_id,
        len(payload.chunks),
    )
    coordinator = AICoordinator(settings)
    result = coordinator.analyze(payload)
    logger.info(
        "ai_request_completed review_id=%s available=%s findings=%s",
        payload.review_id,
        result.available,
        len(result.findings),
    )
    return result
