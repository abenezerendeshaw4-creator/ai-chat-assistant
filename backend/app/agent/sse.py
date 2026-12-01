import json
from typing import Any


def format_sse(event: str, data: dict[str, Any]) -> str:
    """One Server-Sent Event. JSON never contains raw newlines, so a single data line is safe."""
    return f"event: {event}\ndata: {json.dumps(data, default=str)}\n\n"
