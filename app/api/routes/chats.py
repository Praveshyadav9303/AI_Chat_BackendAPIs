from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.routes.auth import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.chat import (
    ChatCreate,
    ChatDetailRead,
    ChatMessagesCreate,
    ChatMessagesResponse,
    ChatRead,
    ChatUpdate,
    RecentChatsResponse,
    UserContextCreate,
    UserContextRead,
    UserContextUpdate,
)
from app.services.chat_service import ChatService

router = APIRouter()
chat_service = ChatService()


@router.post("/chats", response_model=ChatRead, status_code=status.HTTP_201_CREATED)
def create_chat(
    payload: ChatCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ChatRead:
    return chat_service.create_chat(db, current_user.id, payload)


@router.get("/chats/recent", response_model=RecentChatsResponse)
def get_recent_chats(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1, le=100)] = 20,
    include_archived: bool = False,
) -> RecentChatsResponse:
    return chat_service.get_recent_chats(db, current_user.id, page, size, include_archived)


@router.get("/chats/{chat_id}", response_model=ChatDetailRead)
def get_chat(
    chat_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ChatDetailRead:
    return chat_service.get_chat(db, current_user.id, chat_id)


@router.patch("/chats/{chat_id}", response_model=ChatRead)
def update_chat(
    chat_id: UUID,
    payload: ChatUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ChatRead:
    return chat_service.update_chat(db, current_user.id, chat_id, payload)


@router.delete("/chats/{chat_id}", response_model=ChatRead)
def delete_chat(
    chat_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ChatRead:
    return chat_service.soft_delete_chat(db, current_user.id, chat_id)


@router.post("/chats/{chat_id}/restore", response_model=ChatRead)
def restore_chat(
    chat_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ChatRead:
    return chat_service.restore_chat(db, current_user.id, chat_id)


@router.post(
    "/chats/{chat_id}/messages",
    response_model=ChatMessagesResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_chat_messages(
    chat_id: UUID,
    payload: ChatMessagesCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ChatMessagesResponse:
    chat, messages = chat_service.add_messages(db, current_user.id, chat_id, payload)
    return ChatMessagesResponse(chat=chat, messages=messages)


@router.get("/users/context", response_model=UserContextRead)
def get_user_context(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> UserContextRead:
    return chat_service.get_user_context(db, current_user.id)


@router.post("/users/context", response_model=UserContextRead, status_code=status.HTTP_201_CREATED)
def create_user_context(
    payload: UserContextCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> UserContextRead:
    return chat_service.create_user_context(db, current_user.id, payload)


@router.patch("/users/context", response_model=UserContextRead)
def update_user_context(
    payload: UserContextUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> UserContextRead:
    return chat_service.update_user_context(db, current_user.id, payload)
