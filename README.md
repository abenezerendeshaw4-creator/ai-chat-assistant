# AI Chat Assistant

A full-stack chat assistant that can use tools: web search, a calculator, and the current time. Replies stream token by token over Server-Sent Events, and conversations are saved per user behind JWT auth.

## Stack

**Backend:** FastAPI · LangChain 1.x / LangGraph (tool-calling ReAct agent) · SQLAlchemy 2 · PostgreSQL/SQLite · PyJWT + bcrypt · pytest
**Frontend:** React 19 · TypeScript · Vite · Vitest
**Ops:** Docker Compose (nginx serves the frontend and proxies `/api` with buffering off for SSE) · GitHub Actions

## How a message flows

```
React ──POST /api/chat/stream (Bearer JWT)──► FastAPI
                                              │ save user message, load last N messages
                                              ▼
                                   LangGraph agent  ◄──►  tools: web_search (Tavily), calculator, current_time
                                              │ astream(stream_mode=["messages","updates"])
                                              ▼
            SSE: conversation → token… / tool_call / tool_result → done | error
                                              │
                                   save assistant message + tool call log
```

- **Streaming.** The browser's `EventSource` can't send a POST body or an `Authorization` header. The frontend reads `fetch()`'s body stream instead, through a small incremental SSE parser (`src/lib/sse.ts`) that handles events split across network chunks.
- **Tool calls in the UI.** The backend sends complete tool calls from LangGraph's `updates` stream, not partial argument fragments, so the UI can show `calculator(1250 * 0.15)` running and then its result.
- **Model-agnostic.** `LLM_MODEL` is any `provider:model` string that LangChain's `init_chat_model` supports, such as `anthropic:claude-sonnet-5-5` or `groq:llama-3.3-70b-versatile` (with the `groq` extra).
- **Safe calculator.** It walks a whitelisted AST instead of calling `eval()`, and caps exponents and input length.
- **Auth.** bcrypt hashes and short-lived HS256 access tokens. Login does a dummy hash comparison for unknown emails, so response time doesn't reveal which accounts exist. Conversations are scoped to their owner, and other users get `404`, not `403`.

## Running

```bash
cp .env.example .env        # set JWT_SECRET and ANTHROPIC_API_KEY (TAVILY_API_KEY optional)
docker compose --env-file .env up --build
open http://localhost:8080
```

Local development:

```bash
cd backend && python -m venv .venv && . .venv/bin/activate && pip install -e ".[dev]"
ANTHROPIC_API_KEY=... uvicorn app.main:app --reload       # SQLite by default

cd frontend && npm install && npm run dev                 # http://localhost:5173, proxies /api to :8000
```

## Tests

```bash
cd backend && pytest       # 29 tests, no API keys needed
cd frontend && npm test    # SSE parser and chat state reducer
```

Backend tests run the real LangGraph agent with a scripted chat model (`tests/scripted_model.py`) that returns predefined tool calls and answers. That covers the full loop of model, tool execution, model again, SSE and persistence, deterministically and without network access.

## Layout

```
backend/app/
  agent/        tools, calculator, agent factory, LangGraph → event translation, SSE formatting
  api/          auth, conversations, chat (SSE) routes; auth + agent dependencies
  core/         settings, password hashing, JWT
  db/ models/ schemas/ services/
frontend/src/
  components/   AuthForm, Sidebar, ChatView, MessageBubble, ToolCallCard, Composer
  hooks/        useAuth, useChat, chatReducer (pure, unit-tested)
  lib/          API client, SSE parser, streaming chat client
```

## Roadmap

See [docs/ISSUES.md](docs/ISSUES.md).

## License

MIT
