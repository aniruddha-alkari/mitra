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
  // Fixed position so the scrolling sidebar cannot clip it; opens upward in the lower half.
  const placeMenu = (e, id) => {
    const rect = e.currentTarget.getBoundingClientRect()
    const up = rect.bottom > window.innerHeight / 2
    Object.assign(document.getElementById(`menu-${id}`).style, {
      top: up ? 'auto' : `${rect.bottom}px`,
      bottom: up ? `${window.innerHeight - rect.top}px` : 'auto',
      right: `${window.innerWidth - rect.right}px`,
    })
  }

  const closeMenu = () => document.querySelector('.menu:popover-open')?.hidePopover()

  const choose = (action, session) => {
    closeMenu()
    action(session)
  }

  const renderList = (list) => (
    <ul>
      {list.map((session) => (
        <li key={session.id}>
          <button
            type="button"
            aria-current={session.id === selectedId ? 'true' : undefined}
            onClick={() => onSelect(session.id)}
          >
            {session.title}
          </button>
          <button
            type="button"
            className="dots"
            aria-label={`Options for ${session.title}`}
            popoverTarget={`menu-${session.id}`}
            onClick={(e) => placeMenu(e, session.id)}
          >
            ⋮
          </button>
          {/* popover="auto" gives one open at a time, outside click and Esc. */}
          <div id={`menu-${session.id}`} className="menu" popover="auto">
            <button type="button" onClick={() => choose(onRename, session)}>
              Rename
            </button>
            <button type="button" onClick={() => choose(onPin, session)}>
              {session.pinned ? 'Unpin' : 'Pin'}
            </button>
            <button
              type="button"
              disabled={chats[session.id]?.waiting}
              onClick={() => choose(onDelete, session)}
            >
              Delete
            </button>
          </div>
        </li>
      ))}
    </ul>
  )

  const sorted = sortSessions(sessions)
  const pinned = sorted.filter((session) => session.pinned)

  return (
    <nav aria-label="Chats" onScroll={closeMenu}>
      <button type="button" onClick={onNewChat}>New chat</button>
      {pinned.length > 0 && (
        <>
          <h2>Pinned</h2>
          {renderList(pinned)}
          <hr />
        </>
      )}
      <h2>All chats</h2>
      {renderList(sorted.filter((session) => !session.pinned))}
    </nav>
  )
}
