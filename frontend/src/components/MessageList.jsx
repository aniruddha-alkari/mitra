import { useEffect, useRef, useState } from 'react'
import Markdown from 'react-markdown'

function CodeBlock({ node, ...props }) {
  const pre = useRef(null)
  const [label, setLabel] = useState('Copy')

  async function copy() {
    try {
      await navigator.clipboard.writeText(pre.current.textContent)
      setLabel('Copied')
    } catch {
      setLabel('Copy failed')
    }
    setTimeout(() => setLabel('Copy'), 2000)
  }

  return (
    <div className="code">
      <button type="button" onClick={copy}>{label}</button>
      <pre ref={pre} {...props} />
    </div>
  )
}

export default function MessageList({ messages, waiting }) {
  const end = useRef(null)

  useEffect(() => {
    end.current.scrollIntoView()
  }, [messages, waiting])

  return (
    <div className="messages" aria-live="polite">
      {messages?.length === 0 && !waiting && (
        <p className="greeting">Hi, I am Mitra. How can I help you?</p>
      )}
      {messages?.map((message, index) => (
        // Messages are only appended, so the index is a stable key.
        <div key={index} className={`message ${message.role}`}>
          {message.role === 'assistant' ? (
            // react-markdown ignores raw HTML unless a plugin enables it.
            <Markdown components={{ pre: CodeBlock }}>{message.content}</Markdown>
          ) : (
            message.content
          )}
        </div>
      ))}
      {waiting && (
        <div className="message thinking" role="img" aria-label="Thinking">
          <span /><span /><span />
        </div>
      )}
      <div ref={end} />
    </div>
  )
}
