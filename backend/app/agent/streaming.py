from collections.abc import AsyncIterator
from typing import Any

from langchain_core.messages import AIMessage, BaseMessage, ToolMessage

from app.agent.events import AgentEvent, FinalEvent, TokenEvent, ToolCallEvent, ToolResultEvent
from app.agent.factory import Agent

MAX_TOOL_RESULT_CHARS = 2_000


def text_of(message: BaseMessage) -> str:
    """Message content as plain text (some providers return a list of content blocks)."""
    content = message.content
    if isinstance(content, str):
        return content
    return "".join(
        block.get("text", "") if isinstance(block, dict) else str(block)
        for block in content
        if not isinstance(block, dict) or block.get("type") == "text"
    )


async def stream_agent(agent: Agent, messages: list[dict[str, str]]) -> AsyncIterator[AgentEvent]:
    """
    Runs the agent and translates LangGraph's stream into UI-level events:
    tokens as they are generated, complete tool calls, tool results, and one final event.
    """
    tool_events: list[dict[str, Any]] = []
    tool_names: dict[str, str] = {}
    final_text = ""

    async for mode, chunk in agent.astream(
        {"messages": messages}, stream_mode=["messages", "updates"]
    ):
        if mode == "messages":
            message, _meta = chunk
            if isinstance(message, AIMessage):  # includes AIMessageChunk
                text = text_of(message)
                if text:
                    yield TokenEvent(text)
            elif isinstance(message, ToolMessage):
                content = text_of(message)[:MAX_TOOL_RESULT_CHARS]
                name = tool_names.get(message.tool_call_id, message.name or "tool")
                tool_events.append({"type": "result", "id": message.tool_call_id, "name": name})
                yield ToolResultEvent(message.tool_call_id, name, content)
            continue

        # "updates": complete node outputs. Tool calls are read here, fully assembled,
        # rather than stitched together from streamed argument fragments.
        for node_output in chunk.values():
            for message in (node_output or {}).get("messages", []):
                if not isinstance(message, AIMessage):
                    continue
                for call in message.tool_calls:
                    tool_names[call["id"]] = call["name"]
                    tool_events.append(
                        {
                            "type": "call",
                            "id": call["id"],
                            "name": call["name"],
                            "args": call["args"],
                        }
                    )
                    yield ToolCallEvent(call["id"], call["name"], call["args"])
                if not message.tool_calls:
                    final_text = text_of(message)

    yield FinalEvent(final_text, tool_events)
