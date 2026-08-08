"""Chat schemas for the AI service."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class ChatHistoryItem(BaseModel):
    role: Literal["user", "assistant", "system", "USER", "ASSISTANT", "SYSTEM"]
    content: str = Field(max_length=8000)


class ChatRequest(BaseModel):
    conversation_id: str
    user_id: str
    message: str = Field(min_length=1, max_length=4000)
    history: list[ChatHistoryItem] = Field(default_factory=list)
    context: dict[str, Any] = Field(default_factory=dict)


class ChatResponse(BaseModel):
    available: bool = True
    reply: str | None = None
    message: str | None = None
    category: str | None = None
