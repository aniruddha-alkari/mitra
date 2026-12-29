import sqlite3

import pytest

from database import repository
from database.connection import SCHEMA_PATH, get_connection


@pytest.fixture
def db_path(tmp_path):
    return tmp_path / "test.db"


@pytest.fixture
def conn(db_path):
    connection = get_connection(db_path)
    yield connection
    connection.close()


def test_new_session_has_defaults(conn):
    session = repository.create_session(conn)
    assert session["title"] == "New chat"
    assert session["system_prompt"] == ""
    assert session["temperature"] == 0.7
    assert session["max_tokens"] == 1024
    assert session["created_at"]


def test_old_column_default_is_not_used(conn):
    # A database created before the default changed to "".
    conn.executescript(
        "DROP TABLE messages; DROP TABLE sessions;"
        + SCHEMA_PATH.read_text(encoding="utf-8").replace(
            "system_prompt TEXT NOT NULL DEFAULT ''",
            "system_prompt TEXT NOT NULL DEFAULT 'old'",
        )
    )
    assert repository.create_session(conn)["system_prompt"] == ""


def test_sessions_list_newest_first(conn):
    first = repository.create_session(conn)
    second = repository.create_session(conn)
    assert repository.list_sessions(conn) == [second, first]


def test_missing_session_is_none(conn):
    assert repository.get_session(conn, 999) is None
    assert repository.update_session_settings(conn, 999, "t", "p", 1.0, 10) is None


def test_settings_update_persists(conn, db_path):
    target = repository.create_session(conn)
    other = repository.create_session(conn)
    updated = repository.update_session_settings(
        conn, target["id"], "Trip", "Be brief.", 0.2, 256
    )

    reopened = get_connection(db_path)
    assert repository.get_session(reopened, target["id"]) == updated
    assert repository.get_session(reopened, other["id"]) == other
    reopened.close()

    assert updated["title"] == "Trip"
    assert updated["system_prompt"] == "Be brief."
    assert updated["temperature"] == 0.2
    assert updated["max_tokens"] == 256


def test_messages_oldest_first_per_session(conn):
    session = repository.create_session(conn)
    other = repository.create_session(conn)
    question = repository.add_message(conn, session["id"], "user", "hi")
    repository.add_message(conn, other["id"], "user", "elsewhere")
    answer = repository.add_message(conn, session["id"], "assistant", "hello")
    assert repository.get_messages(conn, session["id"]) == [question, answer]


@pytest.mark.parametrize("session_offset, role", [(1, "user"), (0, "system")])
def test_invalid_message_is_rejected(conn, session_offset, role):
    session = repository.create_session(conn)
    with pytest.raises(sqlite3.IntegrityError):
        repository.add_message(conn, session["id"] + session_offset, role, "hi")
