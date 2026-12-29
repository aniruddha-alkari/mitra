import os

from dotenv import load_dotenv
from groq import Groq, GroqError

from database import repository
from database.connection import get_connection


def get_reply(session_id, user_message):
    """Send the chat to Groq and return the reply. Saves both messages on success."""
    load_dotenv()
    api_key = os.getenv("GROQ_API_KEY")
    model = os.getenv("GROQ_MODEL")
    if not api_key or not model:
        raise RuntimeError("Set GROQ_API_KEY and GROQ_MODEL in .env")

    conn = get_connection()
    try:
        session = repository.get_session(conn, session_id)
        if session is None:
            raise ValueError(f"Session {session_id} not found")

        history = repository.get_messages(conn, session_id)
        messages = []
        if session["system_prompt"]:
            messages.append({"role": "system", "content": session["system_prompt"]})
        messages += [{"role": m["role"], "content": m["content"]} for m in history]
        messages.append({"role": "user", "content": user_message})

        try:
            response = Groq(api_key=api_key).chat.completions.create(
                model=model,
                messages=messages,
                temperature=session["temperature"],
                max_completion_tokens=session["max_tokens"],
            )
        except GroqError as error:
            raise RuntimeError(f"Groq call failed: {error}") from error

        reply = response.choices[0].message.content
        if not reply:
            raise RuntimeError("Groq call failed: empty reply")

        repository.add_message(conn, session_id, "user", user_message)
        repository.add_message(conn, session_id, "assistant", reply)
        if not history:
            # Read again: settings may have changed during the Groq call.
            session = repository.get_session(conn, session_id)
            repository.update_session_settings(
                conn,
                session_id,
                user_message[:30],
                session["system_prompt"],
                session["temperature"],
                session["max_tokens"],
            )
        return reply
    finally:
        conn.close()
