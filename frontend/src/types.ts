export type Role = 'user' | 'assistant'

export interface ToolActivity {
  id: string
  name: string
  args?: Record<string, unknown>
  result?: string
  status: 'running' | 'done'
}

export interface ChatMessage {
  id: string
  role: Role
  content: string
  tools: ToolActivity[]
  pending?: boolean
}

export interface ConversationSummary {
  id: string
  title: string
  updated_at: string
}

export interface ServerMessage {
  id: string
  role: Role
  content: string
  tool_events: Array<{ type: 'call' | 'result'; id: string; name: string; args?: Record<string, unknown> }>
}
