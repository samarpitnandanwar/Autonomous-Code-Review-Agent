"""Developer chat service."""

from __future__ import annotations

import math
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import NotFoundError, ValidationAppError
from app.core.logging import get_logger
from app.models.chat_conversation import ChatConversation
from app.models.enums import ChatMessageRole
from app.models.user import User
from app.repositories.chat import ChatRepository
from app.schemas.chat import (
    ChatConversationCreateRequest,
    ChatConversationDetailResponse,
    ChatConversationResponse,
    ChatConversationUpdateRequest,
    ChatMessageCreateRequest,
    ChatMessageListResponse,
    ChatMessageResponse,
    ChatSendMessageResponse,
    PaginatedChatConversationsResponse,
)
from app.services.ai_chat_client import call_ai_chat
from app.services.chat_context import ChatContextBuilder

logger = get_logger(__name__)


def _total_pages(total: int, page_size: int) -> int:
    return max(1, math.ceil(total / page_size)) if total else 0


def _title_from_message(content: str) -> str:
    cleaned = " ".join(content.strip().split())
    if len(cleaned) <= 60:
        return cleaned or "New conversation"
    return cleaned[:57].rstrip() + "..."


def serialize_conversation(conversation: ChatConversation) -> ChatConversationResponse:
    return ChatConversationResponse(
        id=conversation.id,
        user_id=conversation.user_id,
        project_id=conversation.project_id,
        review_id=conversation.review_id,
        finding_id=conversation.finding_id,
        title=conversation.title,
        project_name=conversation.project.name if conversation.project else None,
        review_branch=conversation.review.branch if conversation.review else None,
        created_at=conversation.created_at,
        updated_at=conversation.updated_at,
        message_count=len(conversation.messages or []),
    )


def serialize_message(message) -> ChatMessageResponse:
    return ChatMessageResponse.model_validate(message)


class ChatService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.chats = ChatRepository(db)
        self.context_builder = ChatContextBuilder(db)
        self.settings = get_settings()

    def create_conversation(
        self,
        user: User,
        payload: ChatConversationCreateRequest,
    ) -> ChatConversationResponse:
        project = self.context_builder.resolve_owned_project(user, payload.project_id)
        review = self.context_builder.resolve_owned_review(user, payload.review_id)
        if review is not None and project is not None and review.project_id != project.id:
            raise ValidationAppError("Review does not belong to the selected project.")
        if review is not None and project is None:
            project = review.project
        finding = self.context_builder.resolve_owned_finding(
            user,
            payload.finding_id,
            review=review,
        )
        if finding is not None and review is None:
            review = self.context_builder.resolve_owned_review(user, finding.review_id)
            project = review.project if review else project

        title = payload.title or "New conversation"
        if finding is not None and not payload.title:
            title = f"Finding: {finding.title[:80]}"
        elif project is not None and not payload.title:
            title = f"Chat · {project.name}"

        conversation = self.chats.create_conversation(
            user_id=user.id,
            project_id=project.id if project else None,
            review_id=review.id if review else None,
            finding_id=finding.id if finding else None,
            title=title[:200],
        )
        self.db.commit()
        refreshed = self.chats.get_owned(conversation.id, user.id)
        assert refreshed is not None
        logger.info(
            "chat_conversation_created conversation_id=%s user_id=%s project_id=%s review_id=%s",
            refreshed.id,
            user.id,
            refreshed.project_id,
            refreshed.review_id,
        )
        return serialize_conversation(refreshed)

    def list_conversations(
        self,
        user: User,
        *,
        project_id: UUID | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> PaginatedChatConversationsResponse:
        if project_id is not None:
            self.context_builder.resolve_owned_project(user, project_id)
        page = max(page, 1)
        page_size = min(max(page_size, 1), 100)
        items, total = self.chats.list_for_user(
            user.id,
            project_id=project_id,
            page=page,
            page_size=page_size,
        )
        return PaginatedChatConversationsResponse(
            items=[serialize_conversation(item) for item in items],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=_total_pages(total, page_size),
        )

    def get_conversation(self, user: User, conversation_id: UUID) -> ChatConversationDetailResponse:
        conversation = self.chats.get_owned(conversation_id, user.id)
        if conversation is None:
            raise NotFoundError("Conversation not found.")
        base = serialize_conversation(conversation)
        return ChatConversationDetailResponse(
            **base.model_dump(),
            messages=[serialize_message(item) for item in conversation.messages],
        )

    def update_conversation(
        self,
        user: User,
        conversation_id: UUID,
        payload: ChatConversationUpdateRequest,
    ) -> ChatConversationResponse:
        conversation = self.chats.get_owned(conversation_id, user.id)
        if conversation is None:
            raise NotFoundError("Conversation not found.")

        data = payload.model_dump(exclude_unset=True)
        if "project_id" in data or "review_id" in data or "finding_id" in data:
            project = self.context_builder.resolve_owned_project(
                user,
                data.get("project_id", conversation.project_id),
            )
            review = self.context_builder.resolve_owned_review(
                user,
                data.get("review_id", conversation.review_id),
            )
            if review is not None and project is not None and review.project_id != project.id:
                raise ValidationAppError("Review does not belong to the selected project.")
            if review is not None and project is None:
                project = review.project
            finding = self.context_builder.resolve_owned_finding(
                user,
                data.get("finding_id", conversation.finding_id),
                review=review,
            )
            conversation.project_id = project.id if project else None
            conversation.review_id = review.id if review else None
            conversation.finding_id = finding.id if finding else None

        if "title" in data and data["title"]:
            conversation.title = data["title"][:200]

        conversation.updated_at = datetime.now(UTC)
        self.db.add(conversation)
        self.db.commit()
        refreshed = self.chats.get_owned(conversation_id, user.id)
        assert refreshed is not None
        return serialize_conversation(refreshed)

    def delete_conversation(self, user: User, conversation_id: UUID) -> None:
        conversation = self.chats.get_owned(conversation_id, user.id)
        if conversation is None:
            raise NotFoundError("Conversation not found.")
        self.chats.delete_owned(conversation)
        self.db.commit()
        logger.info(
            "chat_conversation_deleted conversation_id=%s user_id=%s",
            conversation_id,
            user.id,
        )

    def list_messages(self, user: User, conversation_id: UUID) -> ChatMessageListResponse:
        conversation = self.chats.get_owned(conversation_id, user.id)
        if conversation is None:
            raise NotFoundError("Conversation not found.")
        messages = conversation.messages or []
        return ChatMessageListResponse(
            items=[serialize_message(item) for item in messages],
            total=len(messages),
        )

    def send_message(
        self,
        user: User,
        conversation_id: UUID,
        payload: ChatMessageCreateRequest,
    ) -> ChatSendMessageResponse:
        if len(payload.content) > self.settings.max_chat_message_length:
            raise ValidationAppError("Message exceeds the maximum allowed length.")

        conversation = self.chats.get_owned(conversation_id, user.id)
        if conversation is None:
            raise NotFoundError("Conversation not found.")

        finding_id = payload.finding_id or conversation.finding_id
        if payload.finding_id is not None:
            finding = self.context_builder.resolve_owned_finding(
                user,
                payload.finding_id,
                review=conversation.review,
            )
            conversation.finding_id = finding.id if finding else None

        existing_count = self.chats.count_messages(conversation.id)
        user_message = self.chats.add_message(
            conversation_id=conversation.id,
            role=ChatMessageRole.USER.value,
            content=payload.content,
        )

        if existing_count == 0 and (
            not conversation.title or conversation.title == "New conversation"
        ):
            conversation.title = _title_from_message(payload.content)

        conversation.updated_at = datetime.now(UTC)
        self.db.add(conversation)
        self.db.commit()
        self.db.refresh(user_message)

        context = self.context_builder.build(
            user,
            project_id=conversation.project_id,
            review_id=conversation.review_id,
            finding_id=finding_id,
        )

        history_limit = self.settings.max_chat_history_messages
        history_rows = self.chats.list_messages(conversation.id)[-(history_limit):]
        history = [
            {"role": row.role.lower(), "content": row.content}
            for row in history_rows
            if row.id != user_message.id
        ]

        logger.info(
            "chat_message_created conversation_id=%s message_id=%s user_id=%s project_id=%s review_id=%s",
            conversation.id,
            user_message.id,
            user.id,
            conversation.project_id,
            conversation.review_id,
        )

        available, reply, error = call_ai_chat(
            conversation_id=str(conversation.id),
            user_id=str(user.id),
            message=payload.content,
            history=history,
            context=context,
        )

        assistant_message = None
        if available and reply:
            assistant_message = self.chats.add_message(
                conversation_id=conversation.id,
                role=ChatMessageRole.ASSISTANT.value,
                content=reply,
            )
            conversation.updated_at = datetime.now(UTC)
            self.db.add(conversation)
            self.db.commit()
            self.db.refresh(assistant_message)
            logger.info(
                "chat_assistant_replied conversation_id=%s message_id=%s",
                conversation.id,
                assistant_message.id,
            )
        else:
            # Persist a safe assistant notice so the user message is not orphaned.
            notice = error or "AI assistance is currently unavailable."
            assistant_message = self.chats.add_message(
                conversation_id=conversation.id,
                role=ChatMessageRole.ASSISTANT.value,
                content=notice,
            )
            conversation.updated_at = datetime.now(UTC)
            self.db.add(conversation)
            self.db.commit()
            self.db.refresh(assistant_message)
            logger.warning(
                "chat_ai_unavailable conversation_id=%s",
                conversation.id,
            )

        refreshed = self.chats.get_owned(conversation_id, user.id)
        assert refreshed is not None
        return ChatSendMessageResponse(
            user_message=serialize_message(user_message),
            assistant_message=serialize_message(assistant_message) if assistant_message else None,
            conversation=serialize_conversation(refreshed),
            ai_available=available,
            error=None if available else (error or "AI assistance is currently unavailable."),
        )
