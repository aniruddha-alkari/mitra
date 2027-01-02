const BASE_URL = 'http://localhost:8000'

async function request(path, options) {
  const response = await fetch(BASE_URL + path, options)
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    const detail = body?.detail
    throw new Error(typeof detail === 'string' ? detail : `Request failed (${response.status})`)
  }
  return response.status === 204 ? null : response.json()
}

export const getModels = () => request('/models')

export const listSessions = () => request('/sessions')

export const createSession = () => request('/sessions', { method: 'POST' })

export const updateSession = (sessionId, changes) =>
  request(`/sessions/${sessionId}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(changes),
  })

export const deleteSession = (sessionId) =>
  request(`/sessions/${sessionId}`, { method: 'DELETE' })

export const getMessages = (sessionId) => request(`/sessions/${sessionId}/messages`)

export const sendMessage = (sessionId, message, replaceId) =>
  request(`/sessions/${sessionId}/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, replace_id: replaceId }),
  })

export const updateSettings = (sessionId, settings) =>
  request(`/sessions/${sessionId}/settings`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(settings),
  })
