import { useRef, useState } from 'react'

import { updateSettings } from '../api/client'

// Mounted with key={session.id}, so switching chats reloads the values.
export default function SettingsPanel({ session, onSaved }) {
  const [systemPrompt, setSystemPrompt] = useState(session.system_prompt)
  const [temperature, setTemperature] = useState(String(session.temperature))
  const [maxTokens, setMaxTokens] = useState(String(session.max_tokens))
  const [status, setStatus] = useState('')
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)
  const form = useRef(null)

  async function handleSubmit(event) {
    event.preventDefault()
    setStatus('')
    setError('')
    setSaving(true)
    try {
      const saved = await updateSettings(session.id, {
        system_prompt: systemPrompt,
        // A blank field is left out, so the backend keeps the current value.
        temperature: temperature === '' ? undefined : Number(temperature),
        max_tokens: maxTokens === '' ? undefined : Number(maxTokens),
      })
      onSaved(saved)
      setTemperature(String(saved.temperature))
      setMaxTokens(String(saved.max_tokens))
      setStatus('Applied')
      // Null after a chat switch, so a late save cannot close the new chat's popup.
      form.current?.closest('[popover]').hidePopover()
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  return (
    <form ref={form} className="settings" onSubmit={handleSubmit} onChange={() => setStatus('')}>
      <label>
        System prompt
        <textarea rows="3" value={systemPrompt} onChange={(e) => setSystemPrompt(e.target.value)} />
      </label>
      <label>
        Temperature
        <input
          type="number"
          min="0"
          max="2"
          step="any"
          value={temperature}
          onChange={(e) => setTemperature(e.target.value)}
        />
      </label>
      <label>
        Max tokens
        <input
          type="number"
          min="1"
          max="4096"
          value={maxTokens}
          onChange={(e) => setMaxTokens(e.target.value)}
        />
      </label>
      <button type="submit" disabled={saving}>Apply</button>
      {status && <p role="status">{status}</p>}
      {error && <p className="error" role="alert">{error}</p>}
    </form>
  )
}
