"""AI chat routes."""

from fastapi import APIRouter, Depends

from app.agents.chat_assistant import ChatAssistant
from app.api.dependencies.auth import require_ai_service_token
from app.core.config import get_settings
from app.core.logging import get_logger
from app.schemas.chat import ChatRequest, ChatResponse

router = APIRouter(prefix="/api/v1", tags=["chat"])
logger = get_logger(__name__)


@router.post("/chat", response_model=ChatResponse)
def chat(
    payload: ChatRequest,
    _: None = Depends(require_ai_service_token),
) -> ChatResponse:
    settings = get_settings()
    logger.info(
        "ai_chat_started conversation_id=%s user_id=%s",
        payload.conversation_id,
        payload.user_id,
    )
    assistant = ChatAssistant(settings)
    result = assistant.chat(payload)
    logger.info(
        "ai_chat_completed conversation_id=%s available=%s category=%s",
        payload.conversation_id,
        result.available,
        result.category,
    )
    return result
