"""Chat API routes."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.api.routes.auth import limiter
from app.core.config import get_settings
from app.db.session import get_db
from app.models.user import User
from app.schemas.chat import (
    ChatConversationCreateRequest,
    ChatConversationDetailResponse,
    ChatConversationResponse,
    ChatConversationUpdateRequest,
    ChatMessageCreateRequest,
    ChatMessageListResponse,
    ChatSendMessageResponse,
    PaginatedChatConversationsResponse,
)
from app.services.chat import ChatService

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post(
    "/conversations",
    response_model=ChatConversationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_conversation(
    payload: ChatConversationCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChatConversationResponse:
    return ChatService(db).create_conversation(current_user, payload)


@router.get("/conversations", response_model=PaginatedChatConversationsResponse)
def list_conversations(
    project_id: UUID | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedChatConversationsResponse:
    return ChatService(db).list_conversations(
        current_user,
        project_id=project_id,
        page=page,
        page_size=page_size,
    )


@router.get("/conversations/{conversation_id}", response_model=ChatConversationDetailResponse)
def get_conversation(
    conversation_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChatConversationDetailResponse:
    return ChatService(db).get_conversation(current_user, conversation_id)


@router.patch("/conversations/{conversation_id}", response_model=ChatConversationResponse)
def update_conversation(
    conversation_id: UUID,
    payload: ChatConversationUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChatConversationResponse:
    return ChatService(db).update_conversation(current_user, conversation_id, payload)


@router.delete(
    "/conversations/{conversation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_conversation(
    conversation_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    ChatService(db).delete_conversation(current_user, conversation_id)


@router.get(
    "/conversations/{conversation_id}/messages",
    response_model=ChatMessageListResponse,
)
def list_messages(
    conversation_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChatMessageListResponse:
    return ChatService(db).list_messages(current_user, conversation_id)


@router.post(
    "/conversations/{conversation_id}/messages",
    response_model=ChatSendMessageResponse,
    status_code=status.HTTP_201_CREATED,
)
@limiter.limit("20/minute")
def send_message(
    request: Request,
    conversation_id: UUID,
    payload: ChatMessageCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChatSendMessageResponse:
    # Rate limit string mirrors CHAT_RATE_LIMIT_PER_MINUTE default (20).
    _ = get_settings().chat_rate_limit_per_minute
    return ChatService(db).send_message(current_user, conversation_id, payload)
