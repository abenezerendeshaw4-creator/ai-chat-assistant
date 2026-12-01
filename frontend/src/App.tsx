import { useCallback, useEffect, useState } from 'react'
import { AuthForm } from './components/AuthForm'
import { ChatView } from './components/ChatView'
import { Sidebar } from './components/Sidebar'
import { useAuth } from './hooks/useAuth'
import { api } from './lib/api'
import type { ConversationSummary } from './types'

export default function App() {
  const { email, checking, login, logout } = useAuth()
  const [conversations, setConversations] = useState<ConversationSummary[]>([])
  const [activeId, setActiveId] = useState<string | null>(null)

  const refresh = useCallback(() => {
    api.conversations().then(setConversations).catch(() => setConversations([]))
  }, [])

  useEffect(() => {
    if (email) refresh()
  }, [email, refresh])

  const handleDelete = useCallback(
    async (id: string) => {
      await api.deleteConversation(id)
      if (id === activeId) setActiveId(null)
      refresh()
    },
    [activeId, refresh],
  )

  const handleLogout = useCallback(() => {
    logout()
    setActiveId(null)
    setConversations([])
  }, [logout])

  if (checking) return null
  if (!email) return <AuthForm onSubmit={login} />

  return (
    <div className="layout">
      <Sidebar
        conversations={conversations}
        activeId={activeId}
        email={email}
        onSelect={setActiveId}
        onDelete={handleDelete}
        onLogout={handleLogout}
      />
      <ChatView conversationId={activeId} onConversationCreated={setActiveId} onReplyFinished={refresh} />
    </div>
  )
}
