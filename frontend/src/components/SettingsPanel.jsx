import { useState } from 'react'

import { updateSettings } from '../api/client'

// Mounted with key={session.id}, so switching chats reloads the values.
export default function SettingsPanel({ session, onSaved }) {
  const [systemPrompt, setSystemPrompt] = useState(session.system_prompt)
  const [temperature, setTemperature] = useState(session.temperature)
  const [maxTokens, setMaxTokens] = useState(String(session.max_tokens))
  const [status, setStatus] = useState('')
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)

  async function handleSubmit(event) {
    event.preventDefault()
    setStatus('')
    setError('')
    setSaving(true)
    try {
      const saved = await updateSettings(session.id, {
        system_prompt: systemPrompt,
        temperature,
        max_tokens: maxTokens === '' ? 1024 : Number(maxTokens),
      })
      onSaved(saved)
      setMaxTokens(String(saved.max_tokens))
      setStatus('Saved')
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  return (
    <form className="settings" onSubmit={handleSubmit} onChange={() => setStatus('')}>
      <label>
        System prompt
        <textarea rows="3" value={systemPrompt} onChange={(e) => setSystemPrompt(e.target.value)} />
      </label>
      <label>
        Temperature: {temperature}
        <input
          type="range"
          min="0"
          max="2"
          step="0.1"
          value={temperature}
          onChange={(e) => setTemperature(Number(e.target.value))}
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
      <button type="submit" disabled={saving}>Save</button>
      {status && <p role="status">{status}</p>}
      {error && <p className="error" role="alert">{error}</p>}
    </form>
  )
}
