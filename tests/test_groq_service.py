from unittest.mock import MagicMock

import pytest
from groq import GroqError

from backend import groq_service
from database import repository
from database.connection import get_connection


@pytest.fixture
def db_path(tmp_path, monkeypatch):
    path = tmp_path / "test.db"
    monkeypatch.setattr(groq_service, "get_connection", lambda: get_connection(path))
    return path


@pytest.fixture
def conn(db_path):
    connection = get_connection(db_path)
    yield connection
    connection.close()


@pytest.fixture
def groq(monkeypatch):
    # Keep the real .env out of tests.
    monkeypatch.setattr(groq_service, "load_dotenv", lambda: None)
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setenv("GROQ_MODEL", "test-model")
    mock = MagicMock()
    monkeypatch.setattr(groq_service, "Groq", mock)
    return mock


def set_reply(groq, content):
    create = groq.return_value.chat.completions.create
    create.return_value.choices[0].message.content = content
    return create


def test_sends_history_and_settings_and_saves(groq, conn):
    session_id = repository.create_session(conn)["id"]
    repository.update_session_settings(conn, session_id, "t", "Be brief.", 0.2, 256)
    repository.add_message(conn, session_id, "user", "hi")
    repository.add_message(conn, session_id, "assistant", "hello")
    create = set_reply(groq, "fine")

    assert groq_service.get_reply(session_id, "how are you?") == "fine"

    groq.assert_called_once_with(api_key="test-key")
    create.assert_called_once_with(
        model="test-model",
        messages=[
            {"role": "system", "content": "Be brief."},
            {"role": "user", "content": "hi"},
            {"role": "assistant", "content": "hello"},
            {"role": "user", "content": "how are you?"},
        ],
        temperature=0.2,
        max_completion_tokens=256,
    )
    saved = repository.get_messages(conn, session_id)[2:]
    assert [(m["role"], m["content"]) for m in saved] == [
        ("user", "how are you?"),
        ("assistant", "fine"),
    ]


@pytest.mark.parametrize("error, content", [(GroqError("boom"), "x"), (None, None)])
def test_failed_call_saves_nothing(groq, conn, error, content):
    session_id = repository.create_session(conn)["id"]
    set_reply(groq, content).side_effect = error
    with pytest.raises(RuntimeError, match="Groq call failed"):
        groq_service.get_reply(session_id, "hi")
    assert repository.get_messages(conn, session_id) == []


@pytest.mark.parametrize("name", ["GROQ_API_KEY", "GROQ_MODEL"])
def test_missing_setting(groq, db_path, monkeypatch, name):
    monkeypatch.delenv(name)
    with pytest.raises(RuntimeError, match=name):
        groq_service.get_reply(1, "hi")
    groq.assert_not_called()


def test_missing_session(groq, db_path):
    with pytest.raises(ValueError, match="999"):
        groq_service.get_reply(999, "hi")
    groq.assert_not_called()


def test_empty_prompt_sends_no_system_message(groq, conn):
    session_id = repository.create_session(conn)["id"]
    create = set_reply(groq, "ok")
    groq_service.get_reply(session_id, "hi")
    assert create.call_args.kwargs["messages"] == [{"role": "user", "content": "hi"}]


def test_title_comes_from_first_message_only(groq, conn):
    session_id = repository.create_session(conn)["id"]
    set_reply(groq, "ok")
    first = "a" * 30 + "cut off"
    groq_service.get_reply(session_id, first)
    groq_service.get_reply(session_id, "second")
    assert repository.get_session(conn, session_id)["title"] == "a" * 30


def test_title_keeps_settings_changed_during_call(groq, conn):
    session_id = repository.create_session(conn)["id"]
    create = set_reply(groq, "ok")

    def change_settings(**kwargs):
        repository.update_session_settings(conn, session_id, "New chat", "new", 1.5, 99)
        return create.return_value

    create.side_effect = change_settings
    groq_service.get_reply(session_id, "hi")

    session = repository.get_session(conn, session_id)
    assert (session["title"], session["system_prompt"]) == ("hi", "new")
    assert (session["temperature"], session["max_tokens"]) == (1.5, 99)


@pytest.mark.parametrize("during_call", [False, True])
def test_renamed_title_is_kept(groq, conn, during_call):
    session_id = repository.create_session(conn)["id"]
    create = set_reply(groq, "ok")

    def rename(**kwargs):
        repository.rename_session(conn, session_id, "Mine")
        return create.return_value

    if during_call:
        create.side_effect = rename
    else:
        rename()
    groq_service.get_reply(session_id, "hi")
    assert repository.get_session(conn, session_id)["title"] == "Mine"
