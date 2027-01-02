import os
import re

from dotenv import load_dotenv
from groq import Groq, GroqError
from groq import RateLimitError as GroqRateLimitError
from openai import OpenAI, OpenAIError
from openai import RateLimitError as OpenAIRateLimitError

from backend.models import MODELS
from database import repository
from database.connection import get_connection


GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
# The second branch catches reasoning cut off before its closing tag.
THINKING = re.compile(r"<think>.*?</think>|^\s*<think>.*", re.DOTALL)


def ask_model(model, messages, temperature, max_tokens):
    """Call the model's provider and return the reply text."""
    provider = MODELS.get(model)
    if provider is None:
        raise RuntimeError(f"{model} is not available. Choose another model.")
    load_dotenv()
    key_name = "GROQ_API_KEY" if provider == "groq" else "GEMINI_API_KEY"
    api_key = os.getenv(key_name)
    if not api_key:
        raise RuntimeError(f"Set {key_name} in .env to use {model}")

    try:
        if provider == "groq":
            client, extra = Groq(api_key=api_key), {}
        else:
            client = OpenAI(api_key=api_key, base_url=GEMINI_URL)
            extra = {"reasoning_effort": "low"}
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
            max_completion_tokens=max_tokens,
            **extra,
        )
    except (GroqRateLimitError, OpenAIRateLimitError) as error:
        raise RuntimeError(
            f"Limit reached for {model}. Try later or choose another model."
        ) from error
    except (GroqError, OpenAIError) as error:
        raise RuntimeError(f"Call to {model} failed: {error}") from error

    reply = response.choices[0].message.content if response.choices else None
    reply = THINKING.sub("", reply or "").strip()
    if not reply:
        raise RuntimeError(f"Empty reply from {model}. Try raising max tokens.")
    return reply


def get_reply(session_id, user_message, replace_id=None):
    """Send the chat to its model, save the exchange and return the reply.

    A new message is saved before the call. With replace_id, only that user
    message and its reply change, and only after the reply succeeds.
    """
    conn = get_connection()
    try:
        session = repository.get_session(conn, session_id)
        if session is None:
            raise ValueError(f"Session {session_id} not found")

        history = repository.get_messages(conn, session_id)
        if replace_id is None:
            target = repository.add_message(conn, session_id, "user", user_message)
        else:
            index = next(
                (
                    i
                    for i, m in enumerate(history)
                    if m["id"] == replace_id and m["role"] == "user"
                ),
                None,
            )
            if index is None:
                raise ValueError("Message not found")
            target, history = history[index], history[:index]

        messages = []
        if session["system_prompt"]:
            messages.append({"role": "system", "content": session["system_prompt"]})
        messages += [{"role": m["role"], "content": m["content"]} for m in history]
        messages.append({"role": "user", "content": user_message})

        reply = ask_model(
            session["model"], messages, session["temperature"], session["max_tokens"]
        )

        # Read again: the chat may be renamed or deleted during the model call.
        # The message must still be there, as a new chat can reuse the session id.
        session = repository.get_session(conn, session_id)
        if session is None or target not in repository.get_messages(conn, session_id):
            raise ValueError("Session not found")

        if replace_id is None:
            repository.add_message(conn, session_id, "assistant", reply, target["id"])
        else:
            repository.update_exchange(
                conn, session_id, replace_id, user_message, reply
            )
        answered = any(m["role"] == "assistant" for m in history)
        if not answered and session["title"] == "New chat":
            repository.rename_session(conn, session_id, user_message[:30])
        return reply
    finally:
        conn.close()
