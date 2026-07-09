"""chat history tables

Revision ID: 202607080001
Revises: 202607050001
Create Date: 2026-07-08 00:01:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "202607080001"
down_revision: Union[str, None] = "202607050001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    chat_status = postgresql.ENUM("active", "archived", "deleted", name="chat_status")
    message_role = postgresql.ENUM("user", "assistant", "system", name="message_role")
    chat_status.create(op.get_bind(), checkfirst=True)
    message_role.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "user_contexts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("preferences", sa.JSON(), nullable=False),
        sa.Column("memory", sa.JSON(), nullable=False),
        sa.Column("profile", sa.JSON(), nullable=False),
        sa.Column("conversation_context", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_user_contexts_user_id_users"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_user_contexts")),
        sa.UniqueConstraint("user_id", name="uq_user_contexts_user_id"),
    )
    op.create_index("ix_user_contexts_created_at", "user_contexts", ["created_at"], unique=False)
    op.create_index("ix_user_contexts_updated_at", "user_contexts", ["updated_at"], unique=False)
    op.create_index("ix_user_contexts_user_id", "user_contexts", ["user_id"], unique=False)

    op.create_table(
        "chat_sessions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("status", postgresql.ENUM("active", "archived", "deleted", name="chat_status", create_type=False), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_chat_sessions_user_id_users"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_chat_sessions")),
    )
    op.create_index("ix_chat_sessions_created_at", "chat_sessions", ["created_at"], unique=False)
    op.create_index("ix_chat_sessions_updated_at", "chat_sessions", ["updated_at"], unique=False)
    op.create_index("ix_chat_sessions_user_id", "chat_sessions", ["user_id"], unique=False)
    op.create_index(
        "ix_chat_sessions_user_status_updated",
        "chat_sessions",
        ["user_id", "status", "updated_at"],
        unique=False,
    )

    op.create_table(
        "chat_messages",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("chat_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("role", postgresql.ENUM("user", "assistant", "system", name="message_role", create_type=False), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("metadata", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["chat_id"], ["chat_sessions.id"], name=op.f("fk_chat_messages_chat_id_chat_sessions"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_chat_messages_user_id_users"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_chat_messages")),
    )
    op.create_index("ix_chat_messages_chat_id", "chat_messages", ["chat_id"], unique=False)
    op.create_index("ix_chat_messages_created_at", "chat_messages", ["created_at"], unique=False)
    op.create_index("ix_chat_messages_user_id", "chat_messages", ["user_id"], unique=False)

    op.create_table(
        "assistant_response_meta",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("message_id", sa.Uuid(), nullable=False),
        sa.Column("chat_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("model_name", sa.String(length=120), nullable=True),
        sa.Column("tokens_used", sa.Integer(), nullable=True),
        sa.Column("response_time_ms", sa.Integer(), nullable=True),
        sa.Column("source_references", sa.JSON(), nullable=False),
        sa.Column("attachments", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["chat_id"], ["chat_sessions.id"], name=op.f("fk_assistant_response_meta_chat_id_chat_sessions"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["message_id"], ["chat_messages.id"], name=op.f("fk_assistant_response_meta_message_id_chat_messages"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_assistant_response_meta_user_id_users"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_assistant_response_meta")),
        sa.UniqueConstraint("message_id", name="uq_assistant_response_meta_message_id"),
    )
    op.create_index("ix_assistant_response_meta_chat_id", "assistant_response_meta", ["chat_id"], unique=False)
    op.create_index("ix_assistant_response_meta_created_at", "assistant_response_meta", ["created_at"], unique=False)
    op.create_index("ix_assistant_response_meta_user_id", "assistant_response_meta", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_assistant_response_meta_user_id", table_name="assistant_response_meta")
    op.drop_index("ix_assistant_response_meta_created_at", table_name="assistant_response_meta")
    op.drop_index("ix_assistant_response_meta_chat_id", table_name="assistant_response_meta")
    op.drop_table("assistant_response_meta")

    op.drop_index("ix_chat_messages_user_id", table_name="chat_messages")
    op.drop_index("ix_chat_messages_created_at", table_name="chat_messages")
    op.drop_index("ix_chat_messages_chat_id", table_name="chat_messages")
    op.drop_table("chat_messages")

    op.drop_index("ix_chat_sessions_user_status_updated", table_name="chat_sessions")
    op.drop_index("ix_chat_sessions_user_id", table_name="chat_sessions")
    op.drop_index("ix_chat_sessions_updated_at", table_name="chat_sessions")
    op.drop_index("ix_chat_sessions_created_at", table_name="chat_sessions")
    op.drop_table("chat_sessions")

    op.drop_index("ix_user_contexts_user_id", table_name="user_contexts")
    op.drop_index("ix_user_contexts_updated_at", table_name="user_contexts")
    op.drop_index("ix_user_contexts_created_at", table_name="user_contexts")
    op.drop_table("user_contexts")

    sa.Enum(name="message_role").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="chat_status").drop(op.get_bind(), checkfirst=True)
