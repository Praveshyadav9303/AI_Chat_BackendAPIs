from math import ceil
from uuid import UUID

from fastapi import status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.chat import (
    AssistantResponseMeta,
    ChatMessage,
    ChatSession,
    ChatStatus,
    MessageRole,
    UserContext,
    utc_now,
)
from app.schemas.chat import (
    ChatCreate,
    ChatMessagesCreate,
    ChatUpdate,
    RecentChatRead,
    RecentChatsResponse,
    UserContextCreate,
    UserContextUpdate,
)
from app.utils.exceptions import AppError


class ChatService:
    def create_user_context(self, db: Session, user_id: UUID, payload: UserContextCreate) -> UserContext:
        existing = self.get_user_context_or_none(db, user_id)
        if existing:
            raise AppError("User context already exists", status.HTTP_409_CONFLICT)

        context = UserContext(user_id=user_id, **payload.model_dump())
        db.add(context)
        db.commit()
        db.refresh(context)
        return context

    def update_user_context(self, db: Session, user_id: UUID, payload: UserContextUpdate) -> UserContext:
        context = self.get_user_context_or_none(db, user_id)
        if not context:
            raise AppError("User context not found", status.HTTP_404_NOT_FOUND)

        for field, value in payload.model_dump(exclude_unset=True).items():
            setattr(context, field, value)
        context.updated_at = utc_now()
        db.commit()
        db.refresh(context)
        return context

    def get_user_context(self, db: Session, user_id: UUID) -> UserContext:
        context = self.get_user_context_or_none(db, user_id)
        if not context:
            raise AppError("User context not found", status.HTTP_404_NOT_FOUND)
        return context

    def get_user_context_or_none(self, db: Session, user_id: UUID) -> UserContext | None:
        return db.scalar(select(UserContext).where(UserContext.user_id == user_id))

    def create_chat(self, db: Session, user_id: UUID, payload: ChatCreate) -> ChatSession:
        chat = ChatSession(user_id=user_id, title=payload.title, status=ChatStatus.active)
        db.add(chat)
        db.commit()
        db.refresh(chat)
        return chat

    def get_chat(self, db: Session, user_id: UUID, chat_id: UUID) -> ChatSession:
        chat = db.scalar(
            select(ChatSession)
            .options(
                selectinload(ChatSession.messages).selectinload(ChatMessage.assistant_response_meta)
            )
            .where(ChatSession.id == chat_id, ChatSession.user_id == user_id)
        )
        if not chat:
            raise AppError("Chat not found", status.HTTP_404_NOT_FOUND)
        return chat

    def get_recent_chats(
        self,
        db: Session,
        user_id: UUID,
        page: int,
        size: int,
        include_archived: bool,
    ) -> RecentChatsResponse:
        statuses = [ChatStatus.active, ChatStatus.archived] if include_archived else [ChatStatus.active]
        filters = [ChatSession.user_id == user_id, ChatSession.status.in_(statuses)]
        total = db.scalar(select(func.count()).select_from(ChatSession).where(*filters)) or 0
        offset = (page - 1) * size

        chats = db.scalars(
            select(ChatSession)
            .where(*filters)
            .order_by(ChatSession.updated_at.desc())
            .offset(offset)
            .limit(size)
        ).all()

        items = [
            RecentChatRead(
                chat_id=chat.id,
                title=chat.title,
                status=chat.status,
                last_message_preview=self.get_last_message_preview(db, chat.id),
                updated_at=chat.updated_at,
            )
            for chat in chats
        ]
        return RecentChatsResponse(
            items=items,
            page=page,
            size=size,
            total=total,
            pages=ceil(total / size) if total else 0,
        )

    def update_chat(self, db: Session, user_id: UUID, chat_id: UUID, payload: ChatUpdate) -> ChatSession:
        chat = self.get_owned_chat(db, user_id, chat_id)
        updates = payload.model_dump(exclude_unset=True)
        if not updates:
            raise AppError("No chat updates provided")

        if "title" in updates:
            chat.title = updates["title"]
        if "status" in updates:
            chat.status = updates["status"]
        chat.updated_at = utc_now()
        db.commit()
        db.refresh(chat)
        return chat

    def soft_delete_chat(self, db: Session, user_id: UUID, chat_id: UUID) -> ChatSession:
        chat = self.get_owned_chat(db, user_id, chat_id)
        chat.status = ChatStatus.deleted
        chat.updated_at = utc_now()
        db.commit()
        db.refresh(chat)
        return chat

    def restore_chat(self, db: Session, user_id: UUID, chat_id: UUID) -> ChatSession:
        chat = self.get_owned_chat(db, user_id, chat_id)
        chat.status = ChatStatus.active
        chat.updated_at = utc_now()
        db.commit()
        db.refresh(chat)
        return chat

    def add_messages(
        self, db: Session, user_id: UUID, chat_id: UUID, payload: ChatMessagesCreate
    ) -> tuple[ChatSession, list[ChatMessage]]:
        chat = self.get_owned_chat(db, user_id, chat_id)
        if chat.status == ChatStatus.deleted:
            raise AppError("Cannot add messages to a deleted chat", status.HTTP_400_BAD_REQUEST)

        messages: list[ChatMessage] = []
        for item in payload.messages:
            message = ChatMessage(
                chat_id=chat.id,
                user_id=user_id,
                role=item.role,
                content=item.content,
                message_metadata=item.metadata,
            )
            db.add(message)
            db.flush()
            if item.assistant_response_meta:
                if item.role != MessageRole.assistant:
                    raise AppError(
                        "Assistant response metadata can only be attached to assistant messages",
                        status.HTTP_422_UNPROCESSABLE_ENTITY,
                    )
                meta_data = item.assistant_response_meta.model_dump()
                db.add(
                    AssistantResponseMeta(
                        message_id=message.id,
                        chat_id=chat.id,
                        user_id=user_id,
                        **meta_data,
                    )
                )
            messages.append(message)

        chat.updated_at = utc_now()
        db.commit()
        db.refresh(chat)
        for message in messages:
            db.refresh(message)
        return chat, messages

    def get_owned_chat(self, db: Session, user_id: UUID, chat_id: UUID) -> ChatSession:
        chat = db.scalar(select(ChatSession).where(ChatSession.id == chat_id, ChatSession.user_id == user_id))
        if not chat:
            raise AppError("Chat not found", status.HTTP_404_NOT_FOUND)
        return chat

    def get_last_message_preview(self, db: Session, chat_id: UUID) -> str | None:
        content = db.scalar(
            select(ChatMessage.content)
            .where(ChatMessage.chat_id == chat_id)
            .order_by(ChatMessage.created_at.desc())
            .limit(1)
        )
        if not content:
            return None
        return content[:117] + "..." if len(content) > 120 else content
