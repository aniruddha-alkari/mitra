# Step 3: Groq
## Build
- backend/groq_service.py: get_reply(session_id, user_message)
- Load GROQ_API_KEY and GROQ_MODEL from .env
- Use the session's system_prompt, temperature and max_tokens
- Send: system prompt + old messages + new message
- Save the user message and reply only if the Groq call succeeds
- Use functions from database/. No SQL here.
- backend/try_chat.py: creates a session, sends two messages, prints replies
- Add packages to requirements.txt

## Errors
Missing key or failed call: raise a clear error.

## Tests
Mock Groq. Use a temporary database.

## Not now
API, frontend, streaming.

## Done when
pytest passes.