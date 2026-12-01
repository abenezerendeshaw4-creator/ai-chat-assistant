import type { StreamEvent } from '../lib/chatStream'
import type { ChatMessage, ServerMessage, ToolActivity } from '../types'

export interface ChatState {
  messages: ChatMessage[]
  streaming: boolean
  error: string | null
}

export type ChatAction =
  | { type: 'reset' }
  | { type: 'loaded'; messages: ServerMessage[] }
  | { type: 'sent'; text: string; tempId: string }
  | { type: 'stream'; event: StreamEvent }
  | { type: 'aborted' }

export const initialChatState: ChatState = { messages: [], streaming: false, error: null }

/** Applies an update to the in-progress assistant message (always the last one). */
function updateLast(state: ChatState, fn: (m: ChatMessage) => ChatMessage): ChatState {
  const last = state.messages.at(-1)
  if (!last || last.role !== 'assistant') return state
  return { ...state, messages: [...state.messages.slice(0, -1), fn(last)] }
}

export function toolsFromServer(events: ServerMessage['tool_events']): ToolActivity[] {
  // Saved messages are complete, so every tool is done. Call and result share an id.
  const byId = new Map<string, ToolActivity>()
  for (const e of events) {
    const prev = byId.get(e.id)
    byId.set(e.id, { id: e.id, name: e.name, args: e.args ?? prev?.args, status: 'done' })
  }
  return [...byId.values()]
}

export function chatReducer(state: ChatState, action: ChatAction): ChatState {
  switch (action.type) {
    case 'reset':
      return initialChatState
    case 'loaded':
      return {
        ...initialChatState,
        messages: action.messages.map((m) => ({
          id: m.id,
          role: m.role,
          content: m.content,
          tools: toolsFromServer(m.tool_events),
        })),
      }
    case 'sent':
      return {
        streaming: true,
        error: null,
        messages: [
          ...state.messages,
          { id: action.tempId, role: 'user', content: action.text, tools: [] },
          { id: `${action.tempId}-reply`, role: 'assistant', content: '', tools: [], pending: true },
        ],
      }
    case 'aborted':
      return updateLast({ ...state, streaming: false }, (m) => ({ ...m, pending: false }))
    case 'stream':
      return applyStreamEvent(state, action.event)
  }
}

function applyStreamEvent(state: ChatState, event: StreamEvent): ChatState {
  switch (event.type) {
    case 'conversation':
      return state
    case 'token':
      return updateLast(state, (m) => ({ ...m, content: m.content + event.text }))
    case 'tool_call':
      return updateLast(state, (m) => ({
        ...m,
        tools: [...m.tools, { id: event.id, name: event.name, args: event.args, status: 'running' }],
      }))
    case 'tool_result':
      return updateLast(state, (m) => ({
        ...m,
        tools: m.tools.map((t) => (t.id === event.id ? { ...t, result: event.content, status: 'done' } : t)),
      }))
    case 'done':
      return updateLast({ ...state, streaming: false }, (m) => ({ ...m, id: event.message_id, pending: false }))
    case 'error':
      return updateLast({ ...state, streaming: false, error: event.message }, (m) => ({ ...m, pending: false }))
  }
}
