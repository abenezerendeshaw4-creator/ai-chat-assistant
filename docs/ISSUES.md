# Known gaps / planned work

Each item below can be opened as a GitHub issue.

## Bugs

### Text the model writes before a tool call is shown but not saved
If the model says "Let me look that up…" and then calls a tool, those tokens stream to the UI. But `stream_agent` only keeps the last tool-free AI message as `final_text`, so after a reload the message is shorter than what the user saw.
**Done when:** the persisted content matches the streamed content. Add a backend test using a scripted `AIMessage(content="Let me check", tool_calls=[...])`.

### Stopped or failed replies leave an unanswered user message in history
The user message is saved before streaming. If the user presses **Stop** or the model errors, no assistant message is saved. The next request then sends two user messages in a row to the model, and the conversation view shows a question with no answer.
**Done when:** partial replies are saved with a `status` (`complete` / `stopped` / `error`), and history building handles them explicitly.

### Tool results are not persisted
Only tool call metadata is stored. After a reload, tool cards show the call but no output.

## Features

- **Render Markdown** in assistant messages (code blocks, lists, links), sanitised.
- **Per-user rate limiting** on `/api/chat/stream`. Each request can trigger several paid model calls.
- **Token-based history window.** History is currently the last N *messages*, which can still overflow the context window with long messages. Trim by tokens instead.

## Security / ops

- **Move the token out of `localStorage`.** Use an httpOnly, SameSite cookie, add refresh tokens, and add a logout that revokes them.
- **Refuse to start with the default `JWT_SECRET`** outside development.
- **Alembic migrations.** Tables are currently created with `create_all` at startup.
