from tests.conftest import parse_sse


def new_conversation(client, headers, message):
    res = client.post("/api/chat/stream", json={"message": message}, headers=headers)
    return parse_sse(res.text)[0][1]["id"]


def test_lists_only_own_conversations_newest_first(client, auth_headers):
    alice = auth_headers("alice@example.com")
    bob = auth_headers("bob@example.com")
    first = new_conversation(client, alice, "first")
    second = new_conversation(client, alice, "second")
    new_conversation(client, bob, "bob's")

    listed = client.get("/api/conversations", headers=alice).json()

    assert [c["id"] for c in listed] == [second, first]


def test_long_first_messages_are_truncated_into_a_title(client, auth_headers):
    headers = auth_headers()
    conv_id = new_conversation(client, headers, "word " * 50)

    title = client.get(f"/api/conversations/{conv_id}", headers=headers).json()["title"]
    assert len(title) <= 60


def test_delete_conversation(client, auth_headers):
    headers = auth_headers()
    conv_id = new_conversation(client, headers, "temp")

    assert client.delete(f"/api/conversations/{conv_id}", headers=headers).status_code == 204
    assert client.get(f"/api/conversations/{conv_id}", headers=headers).status_code == 404


def test_cannot_delete_someone_elses_conversation(client, auth_headers):
    conv_id = new_conversation(client, auth_headers("alice@example.com"), "mine")
    bob = auth_headers("bob@example.com")
    assert client.delete(f"/api/conversations/{conv_id}", headers=bob).status_code == 404
