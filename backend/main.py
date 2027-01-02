from contextlib import closing
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, StringConstraints

from backend.groq_service import get_reply
from backend.models import MODELS
from database import repository
from database.connection import get_connection

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class Settings(BaseModel):
    # None only marks "not sent": an explicit null is rejected.
    system_prompt: str = None
    temperature: float = Field(None, ge=0, le=2)
    max_tokens: int = Field(None, ge=1, le=4096)
    model: Literal[tuple(MODELS)] = None


NonEmpty = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class SessionChanges(BaseModel):
    # None only marks "not sent": an explicit null is rejected.
    title: NonEmpty = None
    pinned: bool = None


class ChatMessage(BaseModel):
    message: NonEmpty
    replace_id: int = None


def find_session(conn, session_id):
    session = repository.get_session(conn, session_id)
    if session is None:
        raise HTTPException(404, "Session not found")
    return session


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/models")
def list_models():
    return list(MODELS)


@app.get("/sessions")
def list_sessions():
    with closing(get_connection()) as conn:
        return repository.list_sessions(conn)


@app.post("/sessions", status_code=201)
def create_session():
    with closing(get_connection()) as conn:
        return repository.create_session(conn)


@app.get("/sessions/{session_id}")
def get_session(session_id: int):
    with closing(get_connection()) as conn:
        return find_session(conn, session_id)


@app.patch("/sessions/{session_id}")
def update_session(session_id: int, changes: SessionChanges):
    with closing(get_connection()) as conn:
        session = find_session(conn, session_id)
        if changes.title is not None:
            session = repository.rename_session(conn, session_id, changes.title)
        if changes.pinned is not None:
            session = repository.set_pinned(conn, session_id, changes.pinned)
        return session


@app.delete("/sessions/{session_id}", status_code=204)
def delete_session(session_id: int):
    with closing(get_connection()) as conn:
        find_session(conn, session_id)
        repository.delete_session(conn, session_id)


@app.get("/sessions/{session_id}/messages")
def get_messages(session_id: int):
    with closing(get_connection()) as conn:
        find_session(conn, session_id)
        return repository.get_messages(conn, session_id)


@app.patch("/sessions/{session_id}/settings")
def update_settings(session_id: int, settings: Settings):
    with closing(get_connection()) as conn:
        session = find_session(conn, session_id)
        session.update(settings.model_dump(exclude_unset=True))
        return repository.update_session_settings(
            conn,
            session_id,
            session["title"],
            session["system_prompt"],
            session["temperature"],
            session["max_tokens"],
            session["model"],
        )


@app.post("/sessions/{session_id}/chat")
def chat(session_id: int, body: ChatMessage):
    with closing(get_connection()) as conn:
        find_session(conn, session_id)
    try:
        return {"reply": get_reply(session_id, body.message, body.replace_id)}
    except ValueError as error:
        # No such message to replace, or deleted while waiting for the model.
        raise HTTPException(404, str(error)) from error
    except RuntimeError as error:
        raise HTTPException(502, str(error)) from error
