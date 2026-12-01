import type { ChatMessage } from '../types'
import { ToolCallCard } from './ToolCallCard'

export function MessageBubble({ message }: { message: ChatMessage }) {
  const thinking = message.pending && !message.content && message.tools.length === 0
  return (
    <div className={`message ${message.role}`}>
      {message.tools.map((tool) => (
        <ToolCallCard key={tool.id} tool={tool} />
      ))}
      {thinking ? (
        <div className="bubble typing" aria-label="Assistant is typing">
          <span />
          <span />
          <span />
        </div>
      ) : (
        message.content && <div className="bubble">{message.content}</div>
      )}
    </div>
  )
}
