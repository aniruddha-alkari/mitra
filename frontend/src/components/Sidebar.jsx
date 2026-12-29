export default function Sidebar({ sessions, selectedId, onSelect, onNewChat }) {
  return (
    <nav aria-label="Chats">
      <button type="button" onClick={onNewChat}>New chat</button>
      <ul>
        {sessions.map((session) => (
          <li key={session.id}>
            <button
              type="button"
              aria-current={session.id === selectedId ? 'true' : undefined}
              onClick={() => onSelect(session.id)}
            >
              {session.title}
            </button>
          </li>
        ))}
      </ul>
    </nav>
  )
}
