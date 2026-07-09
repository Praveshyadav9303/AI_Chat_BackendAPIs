from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.chat import ChatStatus, MessageRole


JsonDict = dict[str, Any]


class UserContextBase(BaseModel):
    preferences: JsonDict = Field(default_factory=dict)
    memory: JsonDict = Field(default_factory=dict)
    profile: JsonDict = Field(default_factory=dict)
    conversation_context: JsonDict = Field(default_factory=dict)


class UserContextCreate(UserContextBase):
    pass


class UserContextUpdate(BaseModel):
    preferences: JsonDict | None = None
    memory: JsonDict | None = None
    profile: JsonDict | None = None
    conversation_context: JsonDict | None = None


class UserContextRead(UserContextBase):
    id: UUID
    user_id: UUID = Field(serialization_alias="userId")
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class ChatCreate(BaseModel):
    title: str = Field(default="New chat", min_length=1, max_length=255)

    @field_validator("title")
    @classmethod
    def normalize_title(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Title cannot be blank")
        return value


class ChatUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    status: ChatStatus | None = None

    @field_validator("title")
    @classmethod
    def normalize_title(cls, value: str | None) -> str | None:
        if value is None:
            return value
        value = value.strip()
        if not value:
            raise ValueError("Title cannot be blank")
        return value


class AssistantResponseMetaCreate(BaseModel):
    model_name: str | None = Field(default=None, max_length=120)
    tokens_used: int | None = Field(default=None, ge=0)
    response_time_ms: int | None = Field(default=None, ge=0)
    source_references: list[JsonDict] = Field(default_factory=list)
    attachments: list[JsonDict] = Field(default_factory=list)


class AssistantResponseMetaRead(AssistantResponseMetaCreate):
    id: UUID
    message_id: UUID = Field(serialization_alias="messageId")
    chat_id: UUID = Field(serialization_alias="chatId")
    user_id: UUID = Field(serialization_alias="userId")
    created_at: datetime

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class ChatMessageCreate(BaseModel):
    role: MessageRole
    content: str = Field(min_length=1)
    metadata: JsonDict = Field(default_factory=dict)
    assistant_response_meta: AssistantResponseMetaCreate | None = None

    @field_validator("content")
    @classmethod
    def normalize_content(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Content cannot be blank")
        return value


class ChatMessagesCreate(BaseModel):
    messages: list[ChatMessageCreate] = Field(min_length=1, max_length=20)


class ChatMessageRead(BaseModel):
    id: UUID = Field(serialization_alias="messageId")
    chat_id: UUID = Field(serialization_alias="chatId")
    user_id: UUID = Field(serialization_alias="userId")
    role: MessageRole
    content: str
    metadata: JsonDict = Field(validation_alias="message_metadata")
    created_at: datetime
    assistant_response_meta: AssistantResponseMetaRead | None = None

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class ChatRead(BaseModel):
    id: UUID = Field(serialization_alias="chatId")
    user_id: UUID = Field(serialization_alias="userId")
    title: str
    status: ChatStatus
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class ChatDetailRead(ChatRead):
    messages: list[ChatMessageRead]


class RecentChatRead(BaseModel):
    chat_id: UUID = Field(serialization_alias="chatId")
    title: str
    status: ChatStatus
    last_message_preview: str | None = Field(serialization_alias="lastMessagePreview")
    updated_at: datetime

    model_config = ConfigDict(populate_by_name=True)


class RecentChatsResponse(BaseModel):
    items: list[RecentChatRead]
    page: int
    size: int
    total: int
    pages: int


class ChatMessagesResponse(BaseModel):
    chat: ChatRead
    messages: list[ChatMessageRead]
