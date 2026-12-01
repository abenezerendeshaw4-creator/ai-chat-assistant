import { tokenStore } from './api'
import { SSEParser } from './sse'

export type StreamEvent =
  | { type: 'conversation'; id: string }
  | { type: 'token'; text: string }
  | { type: 'tool_call'; id: string; name: string; args: Record<string, unknown> }
  | { type: 'tool_result'; id: string; name: string; content: string }
  | { type: 'done'; message_id: string }
  | { type: 'error'; message: string }

/**
 * POSTs a chat message and yields parsed SSE events. EventSource can't send a body or an
 * Authorization header, so this reads the fetch response stream directly.
 */
export async function* streamChat(
  message: string,
  conversationId: string | null,
  signal?: AbortSignal,
): AsyncGenerator<StreamEvent> {
  const token = tokenStore.get()
  const res = await fetch('/api/chat/stream', {
    method: 'POST',
    signal,
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify({ message, conversation_id: conversationId }),
  })
  if (!res.ok || !res.body) {
    yield { type: 'error', message: `Request failed (${res.status})` }
    return
  }

  const reader = res.body.pipeThrough(new TextDecoderStream()).getReader()
  const parser = new SSEParser()
  while (true) {
    const { value, done } = await reader.read()
    if (done) break
    for (const msg of parser.push(value)) {
      yield { type: msg.event, ...JSON.parse(msg.data) } as StreamEvent
    }
  }
}
