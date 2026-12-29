import { useEffect, useState } from 'react'

import { createSession, getMessages, listSessions, sendMessage } from '../api/client'
import MessageInput from './MessageInput'
import MessageList from './MessageList'

async function loadLatestSession() {
  const [latest] = await listSessions()
  const session = latest ?? (await createSession())
  return { id: session.id, messages: await getMessages(session.id) }
}

// Shared so StrictMode's double effect cannot create two sessions.
let loading

export default function ChatWindow() {
  const [sessionId, setSessionId] = useState(null)
  const [messages, setMessages] = useState([])
  const [text, setText] = useState('')
  const [waiting, setWaiting] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    loading ??= loadLatestSession()
    loading.then(
      (session) => {
        setSessionId(session.id)
        setMessages(session.messages)
      },
      (err) => setError(err.message),
    )
  }, [])

  async function handleSend() {
    const message = text.trim()
    if (!message || waiting || sessionId === null) return
    setWaiting(true)
    setError('')
    try {
      const { reply } = await sendMessage(sessionId, message)
      setMessages((old) => [
        ...old,
        { role: 'user', content: message },
        { role: 'assistant', content: reply },
      ])
      setText('')
    } catch (err) {
      setError(err.message)
    } finally {
      setWaiting(false)
    }
  }

  return (
    <main>
      <h1>Mitra</h1>
      <MessageList messages={messages} waiting={waiting} />
      {error && <p className="error" role="alert">{error}</p>}
      <MessageInput
        text={text}
        onChange={setText}
        onSend={handleSend}
        waiting={waiting}
        ready={sessionId !== null}
      />
    </main>
  )
}
