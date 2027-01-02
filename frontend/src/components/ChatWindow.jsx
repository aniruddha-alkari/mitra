import { useEffect, useRef, useState } from 'react'

import {
  createSession,
  deleteSession,
  getMessages,
  getModels,
  listSessions,
  sendMessage,
  updateSession,
} from '../api/client'
import MessageInput from './MessageInput'
import MessageList from './MessageList'
import ModelPicker from './ModelPicker'
import SettingsPanel from './SettingsPanel'
import Sidebar, { sortSessions } from './Sidebar'

async function loadSessions() {
  const sessions = await listSessions()
  return sessions.length ? sessions : [await createSession()]
}

// Shared so StrictMode's double effect cannot create two sessions.
let loading

// messages stays undefined until loaded.
const NEW_CHAT = { messages: undefined, text: '', waiting: false, error: '', editing: null }

export default function ChatWindow() {
  const [sessions, setSessions] = useState([])
  const [selectedId, setSelectedId] = useState(null)
  const [models, setModels] = useState([])
  // Keyed by session id, so a late reply updates only its own chat.
  const [chats, setChats] = useState({})
  const creating = useRef(false)
  // Current values for code that resumes after an await.
  const latest = useRef({})
  latest.current = { sessions, selectedId }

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
    getModels().then(setModels, (err) => updateChat(latest.current.selectedId, { error: err.message }))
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

  async function changeSession(id, changes) {
    try {
      handleSaved(await updateSession(id, changes))
    } catch (err) {
      updateChat(latest.current.selectedId, { error: err.message })
    }
  }

  function handleRename({ id, title }, value) {
    const next = value.trim()
    if (next && next !== title) changeSession(id, { title: next })
  }

  async function handleDelete({ id, title }) {
    if (!window.confirm(`Delete "${title}"?`)) return
    try {
      await deleteSession(id)
      const rest = latest.current.sessions.filter((s) => s.id !== id)
      setSessions((old) => old.filter((s) => s.id !== id))
      // Dropped because a new chat can reuse the id.
      setChats(({ [id]: _, ...others }) => others)
      if (latest.current.selectedId !== id) return
      if (rest.length) {
        selectSession(sortSessions(rest)[0].id)
      } else {
        const created = await createSession()
        setSessions([created])
        updateChat(created.id, { messages: [] })
        setSelectedId(created.id)
      }
    } catch (err) {
      updateChat(latest.current.selectedId, { error: err.message })
    }
  }

  // With replaceId, only that message and its reply change on success.
  async function send(text, replaceId) {
    const id = selectedId
    const message = text.trim()
    if (!message || chat.waiting || !chat.messages) return
    let messages = chat.messages
    const replacing = replaceId !== undefined
    if (!replacing) messages = [...messages, { role: 'user', content: message }]
    updateChat(id, { messages, waiting: true, error: '', ...(!replacing && { text: '' }) })

    let error = ''
    try {
      const { reply } = await sendMessage(id, message, replaceId)
      const from = replacing ? messages.findIndex((m) => m.id === replaceId) : messages.length - 1
      const answered = messages[from + 1]?.role === 'assistant'
      messages = messages.toSpliced(
        from,
        answered ? 2 : 1,
        { ...messages[from], content: message },
        { ...(answered && messages[from + 1]), role: 'assistant', content: reply },
      )
    } catch (err) {
      error = err.message
    }
    // Reload for the saved ids. The local list stays if this fails.
    try {
      messages = await getMessages(id)
    } catch (err) {
      error ||= err.message
    }
    updateChat(id, { messages, error, waiting: false, ...(replacing && !error && { editing: null }) })
    try {
      setSessions(await listSessions())
    } catch (err) {
      updateChat(id, { error: error || err.message })
    }
  }

  return (
    <div className="layout">
      <Sidebar
        sessions={sessions}
        chats={chats}
        selectedId={selectedId}
        onSelect={selectSession}
        onNewChat={handleNewChat}
        onRename={handleRename}
        onPin={({ id, pinned }) => changeSession(id, { pinned: !pinned })}
        onDelete={handleDelete}
      />
      <main>
        <h1>
          <svg className="logo" viewBox="0 0 24 24" aria-hidden="true">
            <path d="M4 6L12 4L20 12L12 20L4 18L12 12L4 6M12 4L12 20M12 12L20 12" />
            {['4 6', '4 18', '12 4', '12 12', '12 20', '20 12'].map((point) => {
              const [x, y] = point.split(' ')
              return <circle key={point} cx={x} cy={y} r="2" />
            })}
          </svg>
          Mitra
        </h1>
        <MessageList
          key={selectedId}
          messages={chat.messages}
          waiting={chat.waiting}
          error={chat.error}
          editing={chat.editing}
          onEdit={(editing) => updateChat(selectedId, { editing })}
          onSend={send}
        />
        <MessageInput
          key={selectedId}
          text={chat.text}
          onChange={(text) => updateChat(selectedId, { text })}
          onSend={() => send(chat.text)}
          waiting={chat.waiting}
          ready={chat.messages !== undefined}
          modelPicker={
            session &&
            ((onPlace) => (
              <ModelPicker
                models={models}
                session={session}
                onSaved={handleSaved}
                onError={(error) => updateChat(session.id, { error })}
                onPlace={onPlace}
              />
            ))
          }
          settings={
            session && (
              <SettingsPanel key={session.id} session={session} onSaved={handleSaved} />
            )
          }
        />
      </main>
    </div>
  )
}
