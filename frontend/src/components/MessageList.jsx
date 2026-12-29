import { useEffect, useRef } from 'react'

export default function MessageList({ messages, waiting }) {
  const end = useRef(null)

  useEffect(() => {
    end.current.scrollIntoView()
  }, [messages, waiting])

  return (
    <div className="messages" aria-live="polite">
      {messages.map((message, index) => (
        // Messages are only appended, so the index is a stable key.
        <p key={index} className={message.role}>{message.content}</p>
      ))}
      {waiting && <p>Thinking...</p>}
      <div ref={end} />
    </div>
  )
}
