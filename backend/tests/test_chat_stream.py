from langchain_core.messages import AIMessage

from tests.conftest import parse_sse
from tests.scripted_model import ScriptedChatModel, tool_call


def stream(client, headers, message, conversation_id=None):
    body = {"message": message}
    if conversation_id:
        body["conversation_id"] = conversation_id
    res = client.post("/api/chat/stream", json=body, headers=headers)
    assert res.status_code == 200
    assert res.headers["content-type"].startswith("text/event-stream")
    return parse_sse(res.text)


def test_plain_answer_streams_and_is_persisted(client, auth_headers, scripted):
    scripted["model"] = ScriptedChatModel(script=[AIMessage(content="Hello there!")])
    headers = auth_headers()

    events = stream(client, headers, "Hi")

    assert [e for e, _ in events] == ["conversation", "token", "done"]
    assert events[1][1] == {"text": "Hello there!"}

    conv_id = events[0][1]["id"]
    detail = client.get(f"/api/conversations/{conv_id}", headers=headers).json()
    assert detail["title"] == "Hi"
    assert [(m["role"], m["content"]) for m in detail["messages"]] == [
        ("user", "Hi"),
        ("assistant", "Hello there!"),
    ]


def test_tool_calls_are_streamed_executed_and_recorded(client, auth_headers, scripted):
    scripted["model"] = ScriptedChatModel(
        script=[
            tool_call("calculator", {"expression": "1250 * 0.15"}),
            AIMessage(content="15% of 1250 is 187.5."),
        ]
    )
    headers = auth_headers()

    events = stream(client, headers, "What is 15% of 1250?")

    names = [e for e, _ in events]
    assert names == ["conversation", "tool_call", "tool_result", "token", "done"]
    assert events[1][1] == {
        "id": "call_1",
        "name": "calculator",
        "args": {"expression": "1250 * 0.15"},
    }
    assert events[2][1]["content"] == "187.5"

    detail = client.get(f"/api/conversations/{events[0][1]['id']}", headers=headers).json()
    assistant = detail["messages"][-1]
    assert assistant["content"] == "15% of 1250 is 187.5."
    assert [t["type"] for t in assistant["tool_events"]] == ["call", "result"]


def test_follow_up_messages_include_history(client, auth_headers, scripted):
    headers = auth_headers()
    scripted["model"] = ScriptedChatModel(script=[AIMessage(content="Nice to meet you, Abel.")])
    conv_id = stream(client, headers, "My name is Abel")[0][1]["id"]

    model = ScriptedChatModel(script=[AIMessage(content="Your name is Abel.")])
    scripted["model"] = model
    stream(client, headers, "What is my name?", conversation_id=conv_id)

    sent = [m.content for m in model.received[0]]
    assert sent[-3:] == ["My name is Abel", "Nice to meet you, Abel.", "What is my name?"]


def test_model_failure_becomes_an_error_event(client, auth_headers, scripted):
    scripted["model"] = ScriptedChatModel(script=[])  # raises on first call
    events = stream(client, auth_headers(), "Hello?")

    assert [e for e, _ in events] == ["conversation", "error"]
    assert "failed" in events[1][1]["message"]


def test_cannot_post_into_someone_elses_conversation(client, auth_headers, scripted):
    alice = auth_headers("alice@example.com")
    conv_id = stream(client, alice, "secret plans")[0][1]["id"]

    bob = auth_headers("bob@example.com")
    res = client.post(
        "/api/chat/stream", json={"message": "hi", "conversation_id": conv_id}, headers=bob
    )
    assert res.status_code == 404
    assert client.get(f"/api/conversations/{conv_id}", headers=bob).status_code == 404
