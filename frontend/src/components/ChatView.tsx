import { useEffect, useRef } from 'react'
import { useChat } from '../hooks/useChat'
import { Composer } from './Composer'
import { MessageBubble } from './MessageBubble'

interface Props {
  conversationId: string | null
  onConversationCreated: (id: string) => void
  onReplyFinished: () => void
}

export function ChatView({ conversationId, onConversationCreated, onReplyFinished }: Props) {
  const { messages, streaming, error, send, stop } = useChat({ conversationId, onConversationCreated })
  const bottomRef = useRef<HTMLDivElement>(null)
  const wasStreaming = useRef(false)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  useEffect(() => {
    if (wasStreaming.current && !streaming) onReplyFinished()
    wasStreaming.current = streaming
  }, [streaming, onReplyFinished])

  return (
    <section className="chat">
      <div className="messages">
        {messages.length === 0 && (
          <div className="empty">
            <h2>How can I help?</h2>
            <p className="muted">I can search the web, do arithmetic and tell the time.</p>
          </div>
        )}
        {messages.map((m) => (
          <MessageBubble key={m.id} message={m} />
        ))}
        {error && <p className="error">{error}</p>}
        <div ref={bottomRef} />
      </div>
      <Composer streaming={streaming} onSend={send} onStop={stop} />
    </section>
  )
}
