# Step 4: API
## Build
FastAPI routes in backend/. Reuse database/ and groq_service.py.

## Endpoints
GET   /sessions                  list sessions
POST  /sessions                  new chat
GET   /sessions/{id}             one session with settings
GET   /sessions/{id}/messages    chat history
PATCH /sessions/{id}/settings    system_prompt, temperature, max_tokens
POST  /sessions/{id}/chat        send a message, get the reply

## Rules
- system_prompt, temperature, max_tokens are optional.
- New session defaults: temperature 0.7, max_tokens 1024, system_prompt "".
- PATCH changes only the fields that are sent.
- If given: temperature 0 to 2, max_tokens 1 to 4096.
- system_prompt can be empty. If empty, send no system message to Groq.
- Chat message cannot be empty.
- Unknown session: 404. Groq failure: 502.
- After the first reply, set title to the first 30 characters of the first message.
- Allow CORS from http://localhost:5173 (React)

## Also update
- database/ and groq_service.py for the empty system_prompt default, with tests.

## Tests
Use FastAPI TestClient, mock Groq, temporary database.

## Not now
Frontend, login, streaming, delete chat.

## Done when
pytest passes and all endpoints work in /docs.