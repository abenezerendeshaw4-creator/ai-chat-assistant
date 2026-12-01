from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class TokenEvent:
    text: str
    type: str = "token"


@dataclass
class ToolCallEvent:
    id: str
    name: str
    args: dict[str, Any]
    type: str = "tool_call"


@dataclass
class ToolResultEvent:
    id: str
    name: str
    content: str
    type: str = "tool_result"


@dataclass
class FinalEvent:
    content: str
    tool_events: list[dict[str, Any]] = field(default_factory=list)
    type: str = "final"


AgentEvent = TokenEvent | ToolCallEvent | ToolResultEvent | FinalEvent


def to_payload(event: AgentEvent) -> dict[str, Any]:
    data = asdict(event)
    data.pop("type")
    return data
