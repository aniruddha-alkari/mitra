// Pinned first, then newest.
export const sortSessions = (sessions) =>
  [...sessions].sort((a, b) => b.pinned - a.pinned || b.id - a.id)

export default function Sidebar({
  sessions,
  chats,
  selectedId,
  onSelect,
  onNewChat,
  onRename,
  onPin,
  onDelete,
}) {
  return (
    <nav aria-label="Chats">
      <button type="button" onClick={onNewChat}>New chat</button>
      <ul>
        {sortSessions(sessions).map((session) => (
          <li key={session.id}>
            <button
              type="button"
              aria-current={session.id === selectedId ? 'true' : undefined}
              onClick={() => onSelect(session.id)}
            >
              {session.title}
            </button>
            <div className="actions">
              <button
                type="button"
                aria-label={`Rename ${session.title}`}
                onClick={() => onRename(session)}
              >
                Rename
              </button>
              <button
                type="button"
                aria-label={`${session.pinned ? 'Unpin' : 'Pin'} ${session.title}`}
                onClick={() => onPin(session)}
              >
                {session.pinned ? 'Unpin' : 'Pin'}
              </button>
              <button
                type="button"
                aria-label={`Delete ${session.title}`}
                disabled={chats[session.id]?.waiting}
                onClick={() => onDelete(session)}
              >
                Delete
              </button>
            </div>
          </li>
        ))}
      </ul>
    </nav>
  )
}
