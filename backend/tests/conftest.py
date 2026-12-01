import json
import os
from collections.abc import Callable, Iterator

import pytest
from fastapi.testclient import TestClient
from langchain.agents import create_agent
from langchain_core.messages import AIMessage

from app.agent.tools import calculator, current_time
from app.api.deps import get_agent_factory
from app.db import session as db_session
from app.db.base import Base
from app.main import create_app
from tests.scripted_model import ScriptedChatModel

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL", "sqlite:///./test.db")


@pytest.fixture
def scripted() -> dict[str, ScriptedChatModel]:
    """Holder the test fills in; the agent factory reads it per request."""
    return {}


@pytest.fixture
def client(scripted: dict[str, ScriptedChatModel]) -> Iterator[TestClient]:
    db_session.configure(TEST_DATABASE_URL)
    Base.metadata.drop_all(db_session.get_engine())

    def factory():
        model = scripted.get("model") or ScriptedChatModel(script=[AIMessage(content="ok")])
        return create_agent(model, [calculator, current_time], system_prompt="test")

    app = create_app()
    app.dependency_overrides[get_agent_factory] = lambda: factory
    with TestClient(app) as test_client:
        yield test_client
    Base.metadata.drop_all(db_session.get_engine())
    db_session.get_engine().dispose()


@pytest.fixture
def auth_headers(client: TestClient) -> Callable[[str], dict[str, str]]:
    def make(email: str = "user@example.com") -> dict[str, str]:
        creds = {"email": email, "password": "correct-horse"}
        client.post("/api/auth/register", json=creds)
        token = client.post("/api/auth/login", json=creds).json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    return make


def parse_sse(body: str) -> list[tuple[str, dict]]:
    events = []
    for block in body.strip().split("\n\n"):
        lines = dict(line.split(": ", 1) for line in block.splitlines())
        events.append((lines["event"], json.loads(lines["data"])))
    return events
