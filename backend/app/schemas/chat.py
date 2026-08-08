"""Chat API schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ChatConversationCreateRequest(BaseModel):
    title: str | None = Field(default=None, max_length=200)
    project_id: UUID | None = None
    review_id: UUID | None = None
    finding_id: UUID | None = None

    @field_validator("title")
    @classmethod
    def strip_title(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class ChatConversationUpdateRequest(BaseModel):
    title: str | None = Field(default=None, max_length=200)
    project_id: UUID | None = None
    review_id: UUID | None = None
    finding_id: UUID | None = None

    @field_validator("title")
    @classmethod
    def strip_title(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class ChatMessageCreateRequest(BaseModel):
    content: str = Field(min_length=1, max_length=4000)
    finding_id: UUID | None = None

    @field_validator("content")
    @classmethod
    def strip_content(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Message cannot be empty.")
        return cleaned


class ChatMessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    conversation_id: UUID
    role: Literal["USER", "ASSISTANT", "SYSTEM"]
    content: str
    created_at: datetime


class ChatConversationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    project_id: UUID | None
    review_id: UUID | None
    finding_id: UUID | None = None
    title: str
    project_name: str | None = None
    review_branch: str | None = None
    created_at: datetime
    updated_at: datetime
    message_count: int = 0


class ChatConversationDetailResponse(ChatConversationResponse):
    messages: list[ChatMessageResponse] = Field(default_factory=list)


class PaginatedChatConversationsResponse(BaseModel):
    items: list[ChatConversationResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class ChatMessageListResponse(BaseModel):
    items: list[ChatMessageResponse]
    total: int


class ChatSendMessageResponse(BaseModel):
    user_message: ChatMessageResponse
    assistant_message: ChatMessageResponse | None = None
    conversation: ChatConversationResponse
    ai_available: bool = True
    error: str | None = None


class ChatContextPreviewResponse(BaseModel):
    project_id: UUID | None = None
    project_name: str | None = None
    review_id: UUID | None = None
    finding_id: UUID | None = None
    finding_title: str | None = None
    summary: dict[str, Any] = Field(default_factory=dict)
