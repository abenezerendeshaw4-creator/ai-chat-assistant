import logging
import uuid
from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse

from app.agent.events import FinalEvent, to_payload
from app.agent.factory import AgentFactory
from app.agent.sse import format_sse
from app.agent.streaming import stream_agent
from app.api.deps import CurrentUser, Db, get_agent_factory
from app.core.config import get_settings
from app.db.session import new_session
from app.schemas.chat import ChatRequest
from app.services import conversations as svc

log = logging.getLogger(__name__)
router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("/stream")
async def chat_stream(
    body: ChatRequest,
    user: CurrentUser,
    db: Db,
    agent_factory: Annotated[AgentFactory, Depends(get_agent_factory)],
) -> StreamingResponse:
    """
    Streams the assistant's reply as Server-Sent Events:
    conversation → token* / tool_call / tool_result → done | error
    """
    if body.conversation_id is not None:
        conv = svc.get_owned(db, user.id, body.conversation_id)
        if conv is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Conversation not found")
    else:
        conv = svc.start(db, user.id, body.message)

    svc.add_message(db, conv, "user", body.message)
    messages = svc.history(db, conv.id, get_settings().history_messages)

    return StreamingResponse(
        _event_stream(agent_factory, conv.id, messages),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


async def _event_stream(
    agent_factory: AgentFactory, conversation_id: uuid.UUID, messages: list[dict[str, str]]
) -> AsyncIterator[str]:
    yield format_sse("conversation", {"id": str(conversation_id)})
    try:
        agent = agent_factory()
        async for event in stream_agent(agent, messages):
            if isinstance(event, FinalEvent):
                # The request-scoped session is closed once streaming starts; use a fresh one.
                with new_session() as db:
                    conv = svc.get_owned_by_id(db, conversation_id)
                    saved = svc.add_message(db, conv, "assistant", event.content, event.tool_events)
                yield format_sse("done", {"message_id": str(saved.id)})
            else:
                yield format_sse(event.type, to_payload(event))
    except Exception:  # noqa: BLE001 - surface any agent/provider failure to the client
        log.exception("Agent run failed for conversation %s", conversation_id)
        yield format_sse("error", {"message": "The assistant failed to respond. Please try again."})
