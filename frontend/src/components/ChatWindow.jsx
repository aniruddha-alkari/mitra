import { useEffect, useRef, useState } from 'react'

import { createSession, getMessages, listSessions, sendMessage } from '../api/client'
import MessageInput from './MessageInput'
import MessageList from './MessageList'
import SettingsPanel from './SettingsPanel'
import Sidebar from './Sidebar'

async function loadSessions() {
  const sessions = await listSessions()
  return sessions.length ? sessions : [await createSession()]
}

// Shared so StrictMode's double effect cannot create two sessions.
let loading

// messages stays undefined until loaded.
const NEW_CHAT = { messages: undefined, text: '', waiting: false, error: '' }

export default function ChatWindow() {
  const [sessions, setSessions] = useState([])
  const [selectedId, setSelectedId] = useState(null)
  // Keyed by session id, so a late reply updates only its own chat.
  const [chats, setChats] = useState({})
  const [showSettings, setShowSettings] = useState(false)
  const creating = useRef(false)

  const chat = chats[selectedId] ?? NEW_CHAT
  const session = sessions.find((s) => s.id === selectedId)

  function updateChat(id, changes) {
    setChats((old) => ({ ...old, [id]: { ...NEW_CHAT, ...old[id], ...changes } }))
  }

  async function selectSession(id) {
    setSelectedId(id)
    if (chats[id]?.messages) return
    updateChat(id, { error: '' })
    try {
      updateChat(id, { messages: await getMessages(id) })
    } catch (err) {
      updateChat(id, { error: err.message })
    }
  }

  useEffect(() => {
    loading ??= loadSessions()
    loading.then(
      (list) => {
        setSessions(list)
        selectSession(list[0].id)
      },
      // No session is selected yet, so this shows under the null id.
      (err) => updateChat(null, { error: err.message }),
    )
  }, [])

  async function handleNewChat() {
    const empty = chat.messages?.length === 0 && !chat.waiting
    if (empty || creating.current) return
    creating.current = true
    try {
      const session = await createSession()
      setSessions((old) => [session, ...old])
      updateChat(session.id, { messages: [] })
      setSelectedId(session.id)
    } catch (err) {
      updateChat(selectedId, { error: err.message })
    } finally {
      creating.current = false
    }
  }

  function handleSaved(saved) {
    setSessions((old) => old.map((s) => (s.id === saved.id ? saved : s)))
  }

  async function handleSend() {
    const id = selectedId
    const message = chat.text.trim()
    if (!message || chat.waiting || !chat.messages) return
    updateChat(id, { waiting: true, error: '' })
    try {
      const { reply } = await sendMessage(id, message)
      updateChat(id, {
        messages: [
          ...chat.messages,
          { role: 'user', content: message },
          { role: 'assistant', content: reply },
        ],
        text: '',
        waiting: false,
      })
    } catch (err) {
      updateChat(id, { error: err.message, waiting: false })
      return
    }
    try {
      setSessions(await listSessions())
    } catch (err) {
      updateChat(id, { error: err.message })
    }
  }

  return (
    <div className="layout">
      <Sidebar
        sessions={sessions}
        selectedId={selectedId}
        onSelect={selectSession}
        onNewChat={handleNewChat}
      />
      <main>
        <h1>Mitra</h1>
        <button
          type="button"
          aria-expanded={showSettings}
          onClick={() => setShowSettings((open) => !open)}
        >
          Settings
        </button>
        {showSettings && session && (
          <SettingsPanel key={session.id} session={session} onSaved={handleSaved} />
        )}
        <MessageList messages={chat.messages ?? []} waiting={chat.waiting} />
        {chat.error && <p className="error" role="alert">{chat.error}</p>}
        <MessageInput
          key={selectedId}
          text={chat.text}
          onChange={(text) => updateChat(selectedId, { text })}
          onSend={handleSend}
          waiting={chat.waiting}
          ready={chat.messages !== undefined}
        />
      </main>
    </div>
  )
}
