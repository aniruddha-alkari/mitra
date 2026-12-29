from contextlib import closing
from typing import Annotated

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, StringConstraints

from backend.groq_service import get_reply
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


class ChatMessage(BaseModel):
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


def find_session(conn, session_id):
    session = repository.get_session(conn, session_id)
    if session is None:
        raise HTTPException(404, "Session not found")
    return session


@app.get("/health")
def health():
    return {"status": "ok"}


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
        )


@app.post("/sessions/{session_id}/chat")
def chat(session_id: int, body: ChatMessage):
    with closing(get_connection()) as conn:
        find_session(conn, session_id)
    try:
        return {"reply": get_reply(session_id, body.message)}
    except RuntimeError as error:
        raise HTTPException(502, str(error)) from error
