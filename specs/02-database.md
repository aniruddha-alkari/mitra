# Step 2: Database
## Build
In database/ using Python's built-in sqlite3 (no ORM):
- schema.sql, connection.py, repository.py
- Database file: mitra.db

## Tables
sessions: id, title, system_prompt, temperature, max_tokens, created_at
messages: id, session_id, role (user or assistant), content, created_at

## Defaults
title "New chat", system_prompt "You are Mitra, a helpful assistant.",
temperature 0.7, max_tokens 1024

## Functions
create_session, list_sessions (newest first), get_session,
update_session_settings, add_message, get_messages (oldest first)

## Rules
- Turn on SQLite foreign keys.
- Use ? placeholders in all queries.

## Tests
Use a temporary database, never mitra.db.

## Not now
API, Groq, frontend.

## Done when
pytest passes.