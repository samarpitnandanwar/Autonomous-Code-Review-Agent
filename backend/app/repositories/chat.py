"""Chat conversation and message repository."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.chat_conversation import ChatConversation
from app.models.chat_message import ChatMessage


class ChatRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create_conversation(self, **kwargs) -> ChatConversation:
        conversation = ChatConversation(**kwargs)
        self.db.add(conversation)
        self.db.flush()
        return conversation

    def get_owned(self, conversation_id: UUID, user_id: UUID) -> ChatConversation | None:
        stmt = (
            select(ChatConversation)
            .where(
                ChatConversation.id == conversation_id,
                ChatConversation.user_id == user_id,
            )
            .options(
                selectinload(ChatConversation.project),
                selectinload(ChatConversation.review),
                selectinload(ChatConversation.messages),
            )
        )
        return self.db.scalar(stmt)

    def list_for_user(
        self,
        user_id: UUID,
        *,
        project_id: UUID | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[ChatConversation], int]:
        filters = [ChatConversation.user_id == user_id]
        if project_id is not None:
            filters.append(ChatConversation.project_id == project_id)

        total = self.db.scalar(
            select(func.count()).select_from(ChatConversation).where(*filters)
        ) or 0

        stmt = (
            select(ChatConversation)
            .where(*filters)
            .options(
                selectinload(ChatConversation.project),
                selectinload(ChatConversation.review),
                selectinload(ChatConversation.messages),
            )
            .order_by(ChatConversation.updated_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        return list(self.db.scalars(stmt).unique().all()), total

    def delete_owned(self, conversation: ChatConversation) -> None:
        self.db.delete(conversation)

    def add_message(self, **kwargs) -> ChatMessage:
        message = ChatMessage(**kwargs)
        self.db.add(message)
        self.db.flush()
        return message

    def list_messages(
        self,
        conversation_id: UUID,
        *,
        limit: int | None = None,
    ) -> list[ChatMessage]:
        stmt = (
            select(ChatMessage)
            .where(ChatMessage.conversation_id == conversation_id)
            .order_by(ChatMessage.created_at.asc())
        )
        if limit is not None:
            stmt = stmt.limit(limit)
        return list(self.db.scalars(stmt).all())

    def count_messages(self, conversation_id: UUID) -> int:
        return (
            self.db.scalar(
                select(func.count())
                .select_from(ChatMessage)
                .where(ChatMessage.conversation_id == conversation_id)
            )
            or 0
        )
