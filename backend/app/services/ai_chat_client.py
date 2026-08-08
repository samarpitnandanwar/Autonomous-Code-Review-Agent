"""AI service chat client used by the backend."""

from __future__ import annotations

from typing import Any

import httpx

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


def call_ai_chat(
    *,
    conversation_id: str,
    user_id: str,
    message: str,
    history: list[dict[str, str]],
    context: dict[str, Any],
) -> tuple[bool, str | None, str | None]:
    """
    Call the AI service chat endpoint.

    Returns (available, reply_content, error_message).
    """
    settings = get_settings()
    payload = {
        "conversation_id": conversation_id,
        "user_id": user_id,
        "message": message,
        "history": history,
        "context": context,
    }
    try:
        headers = {}
        if settings.ai_service_token:
            headers["X-AI-Service-Token"] = settings.ai_service_token
        with httpx.Client(timeout=settings.chat_ai_timeout_seconds) as client:
            response = client.post(
                f"{settings.ai_service_url.rstrip('/')}/api/v1/chat",
                json=payload,
                headers=headers,
            )
        if response.status_code >= 400:
            logger.warning(
                "AI chat failed status=%s conversation_id=%s",
                response.status_code,
                conversation_id,
            )
            return False, None, "AI assistance is currently unavailable."
        data = response.json()
        if not data.get("available", True):
            return False, None, data.get("message") or "AI assistance is currently unavailable."
        reply = (data.get("reply") or "").strip()
        if not reply:
            return False, None, "AI assistance returned an empty response."
        return True, reply, None
    except Exception as exc:  # noqa: BLE001
        logger.warning(
            "AI chat error conversation_id=%s error_type=%s",
            conversation_id,
            type(exc).__name__,
        )
        return False, None, "AI assistance is currently unavailable."
