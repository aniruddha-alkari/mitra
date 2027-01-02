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

const ICONS = {
  Resend: 'M20 12a8 8 0 1 1-2.5-5.8M20 3v5h-5',
  Edit: 'M4 20h4L19 9l-4-4L4 16v4M13 7l4 4',
  Copy: 'M9 9h11v11H9zM5 15H4V4h11v1',
  Send: 'M12 19V5M5 12l7-7 7 7',
  Cancel: 'M6 6l12 12M18 6L6 18',
}

function IconButton({ label, ...props }) {
  return (
    <button type="button" title={label} aria-label={label} {...props}>
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d={ICONS[label]} />
      </svg>
    </button>
  )
}

function UserMessage({ message, waiting, editing, onEdit, onSend }) {
  const [copied, setCopied] = useState('')
  const saved = message.id !== undefined

  async function copy() {
    try {
      await navigator.clipboard.writeText(message.content)
      setCopied('Copied')
    } catch {
      setCopied('Copy failed')
    }
    setTimeout(() => setCopied(''), 2000)
  }

  if (saved && editing?.id === message.id) {
    const blocked = waiting || !editing.text.trim()
    const submit = () => !blocked && onSend(editing.text, message.id)

    function handleKeyDown(event) {
      if (event.nativeEvent.isComposing) return
      if (event.key === 'Escape') {
        onEdit(null)
      } else if (event.key === 'Enter' && !event.shiftKey) {
        event.preventDefault()
        submit()
      }
    }

    return (
      <div className="edit">
        <textarea
          aria-label="Edit message"
          rows="3"
          value={editing.text}
          onChange={(event) => onEdit({ id: message.id, text: event.target.value })}
          onKeyDown={handleKeyDown}
          readOnly={waiting}
          autoFocus
        />
        <div className="actions">
          <IconButton label="Cancel" onClick={() => onEdit(null)} disabled={waiting} />
          <IconButton label="Send" onClick={submit} disabled={blocked} />
        </div>
      </div>
    )
  }

  return (
    <>
      <div className="message user">{message.content}</div>
      <div className="actions">
        <span role="status">{copied}</span>
        <IconButton
          label="Resend"
          onClick={() => onSend(message.content, message.id)}
          disabled={waiting || !saved}
        />
        <IconButton
          label="Edit"
          onClick={() => onEdit({ id: message.id, text: message.content })}
          disabled={waiting || !saved}
        />
        <IconButton label="Copy" onClick={copy} />
      </div>
    </>
  )
}

export default function MessageList({ messages, waiting, error, ...actions }) {
  const end = useRef(null)

  useEffect(() => {
    end.current.scrollIntoView()
  }, [messages, waiting, error])

  return (
    <div className="messages" aria-live="polite">
      {messages?.length === 0 && !waiting && (
        <p className="greeting">Hi, I am Mitra. How can I help you?</p>
      )}
      {messages?.map((message, index) =>
        // A reply can be inserted mid-list, so key by id. Unsaved messages have none.
        message.role === 'assistant' ? (
          <div key={message.id ?? `new-${index}`} className="message assistant">
            {/* react-markdown ignores raw HTML unless a plugin enables it. */}
            <Markdown components={{ pre: CodeBlock }}>{message.content}</Markdown>
          </div>
        ) : (
          <UserMessage key={message.id ?? `new-${index}`} message={message} waiting={waiting} {...actions} />
        ),
      )}
      {waiting && (
        <div className="message thinking" role="img" aria-label="Thinking">
          <span /><span /><span />
        </div>
      )}
      {error && <p className="error" role="alert">{error}</p>}
      <div ref={end} />
    </div>
  )
}
