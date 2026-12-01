import type { ConversationSummary } from '../types'

interface Props {
  conversations: ConversationSummary[]
  activeId: string | null
  email: string
  onSelect: (id: string | null) => void
  onDelete: (id: string) => void
  onLogout: () => void
}

export function Sidebar({ conversations, activeId, email, onSelect, onDelete, onLogout }: Props) {
  return (
    <aside className="sidebar">
      <button className="new-chat" onClick={() => onSelect(null)}>
        + New chat
      </button>
      <nav>
        {conversations.map((c) => (
          <div key={c.id} className={`conv ${c.id === activeId ? 'active' : ''}`}>
            <button className="conv-title" onClick={() => onSelect(c.id)} title={c.title}>
              {c.title}
            </button>
            <button className="conv-delete" onClick={() => onDelete(c.id)} aria-label={`Delete ${c.title}`}>
              ×
            </button>
          </div>
        ))}
      </nav>
      <footer>
        <span className="muted">{email}</span>
        <button className="link" onClick={onLogout}>
          Sign out
        </button>
      </footer>
    </aside>
  )
}
