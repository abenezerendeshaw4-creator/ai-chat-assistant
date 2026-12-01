import uuid

from fastapi import APIRouter, HTTPException, Response, status

from app.api.deps import CurrentUser, Db
from app.schemas.chat import ConversationDetail, ConversationOut
from app.services import conversations as svc

router = APIRouter(prefix="/api/conversations", tags=["conversations"])


@router.get("", response_model=list[ConversationOut])
def list_conversations(user: CurrentUser, db: Db):
    return svc.list_for_user(db, user.id)


@router.get("/{conversation_id}", response_model=ConversationDetail)
def get_conversation(conversation_id: uuid.UUID, user: CurrentUser, db: Db):
    conv = svc.get_owned(db, user.id, conversation_id)
    if conv is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Conversation not found")
    return conv


@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(conversation_id: uuid.UUID, user: CurrentUser, db: Db):
    conv = svc.get_owned(db, user.id, conversation_id)
    if conv is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Conversation not found")
    svc.delete(db, conv)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
