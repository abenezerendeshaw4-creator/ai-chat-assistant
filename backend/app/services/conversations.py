import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Conversation, Message
from app.models.user import utcnow

TITLE_LENGTH = 60


def get_owned(db: Session, user_id: uuid.UUID, conversation_id: uuid.UUID) -> Conversation | None:
    """Returns the conversation only if it belongs to the user (no existence leak)."""
    conv = db.get(Conversation, conversation_id)
    return conv if conv is not None and conv.user_id == user_id else None


def get_owned_by_id(db: Session, conversation_id: uuid.UUID) -> Conversation:
    """For internal use after ownership was already checked."""
    conv = db.get(Conversation, conversation_id)
    if conv is None:
        raise LookupError(f"Conversation {conversation_id} not found")
    return conv


def list_for_user(db: Session, user_id: uuid.UUID) -> list[Conversation]:
    return list(
        db.scalars(
            select(Conversation)
            .where(Conversation.user_id == user_id)
            .order_by(Conversation.updated_at.desc())
        )
    )


def start(db: Session, user_id: uuid.UUID, first_message: str) -> Conversation:
    title = " ".join(first_message.split())[:TITLE_LENGTH] or "New chat"
    conv = Conversation(user_id=user_id, title=title)
    db.add(conv)
    db.commit()
    return conv


def add_message(
    db: Session,
    conversation: Conversation,
    role: str,
    content: str,
    tool_events: list[dict[str, Any]] | None = None,
) -> Message:
    message = Message(
        conversation_id=conversation.id, role=role, content=content, tool_events=tool_events or []
    )
    db.add(message)
    conversation.updated_at = utcnow()
    db.commit()
    return message


def history(db: Session, conversation_id: uuid.UUID, limit: int) -> list[dict[str, str]]:
    """Last `limit` messages in chronological order, in the agent's input format."""
    rows = db.scalars(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.desc())
        .limit(limit)
    ).all()
    return [{"role": m.role, "content": m.content} for m in reversed(rows)]


def delete(db: Session, conversation: Conversation) -> None:
    db.delete(conversation)
    db.commit()
