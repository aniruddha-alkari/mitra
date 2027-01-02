import sqlite3

import pytest

from backend.models import DEFAULT_MODEL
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
    assert repository.update_session_settings(conn, 999, "t", "p", 1.0, 10, "m") is None


def test_settings_update_persists(conn, db_path):
    target = repository.create_session(conn)
    other = repository.create_session(conn)
    updated = repository.update_session_settings(
        conn, target["id"], "Trip", "Be brief.", 0.2, 256, "gemini-3.8-flash"
    )

    reopened = get_connection(db_path)
    assert repository.get_session(reopened, target["id"]) == updated
    assert repository.get_session(reopened, other["id"]) == other
    reopened.close()

    assert updated["title"] == "Trip"
    assert updated["system_prompt"] == "Be brief."
    assert updated["temperature"] == 0.2
    assert updated["max_tokens"] == 256
    assert updated["model"] == "gemini-3.8-flash"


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


@pytest.mark.parametrize(
    "columns",
    [
        [",\n    model TEXT NOT NULL DEFAULT 'openai/gpt-oss-20b'"],
        [
            ",\n    model TEXT NOT NULL DEFAULT 'openai/gpt-oss-20b'",
            ",\n    pinned INTEGER NOT NULL DEFAULT 0",
        ],
    ],
)
def test_upgrade_keeps_chats(db_path, columns):
    old = SCHEMA_PATH.read_text(encoding="utf-8")
    for column in columns:
        assert column in old
        old = old.replace(column, "")
    before = sqlite3.connect(db_path)
    before.executescript(old)
    before.executescript(
        "INSERT INTO sessions (title) VALUES ('Trip');"
        "INSERT INTO messages (session_id, role, content) VALUES (1, 'user', 'hi');"
    )
    before.close()

    upgraded = get_connection(db_path)
    session = repository.get_session(upgraded, 1)
    assert (session["title"], session["pinned"]) == ("Trip", 0)
    assert session["model"] == DEFAULT_MODEL
    assert [m["content"] for m in repository.get_messages(upgraded, 1)] == ["hi"]
    upgraded.close()


def test_rename_and_pin(conn):
    first = repository.create_session(conn)["id"]
    second = repository.create_session(conn)["id"]
    assert repository.rename_session(conn, first, "Trip")["title"] == "Trip"
    assert repository.set_pinned(conn, first, True)["pinned"] == 1
    assert [s["id"] for s in repository.list_sessions(conn)] == [first, second]
    repository.set_pinned(conn, first, False)
    assert [s["id"] for s in repository.list_sessions(conn)] == [second, first]


def test_delete_removes_only_that_chat(conn):
    target = repository.create_session(conn)["id"]
    other = repository.create_session(conn)["id"]
    repository.add_message(conn, target, "user", "bye")
    kept = repository.add_message(conn, other, "user", "stay")
    repository.delete_session(conn, target)
    assert repository.get_session(conn, target) is None
    assert repository.get_messages(conn, target) == []
    assert repository.get_messages(conn, other) == [kept]


def test_update_exchange_changes_only_that_exchange(conn):
    target = repository.create_session(conn)["id"]
    other = repository.create_session(conn)["id"]
    first = repository.add_message(conn, target, "user", "one")
    kept = repository.add_message(conn, other, "user", "stay")
    answer = repository.add_message(conn, target, "assistant", "two")
    later = repository.add_message(conn, target, "user", "three")
    repository.update_exchange(conn, target, first["id"], "new", "reply")
    assert repository.get_messages(conn, target) == [
        {**first, "content": "new"},
        {**answer, "content": "reply"},
        later,
    ]
    assert repository.get_messages(conn, other) == [kept]


def test_upgrade_adds_reply_to_and_keeps_order(db_path):
    column = ",\n    reply_to INTEGER"
    old = SCHEMA_PATH.read_text(encoding="utf-8")
    assert column in old
    before = sqlite3.connect(db_path)
    before.executescript(old.replace(column, ""))
    before.executescript(
        "INSERT INTO sessions (title) VALUES ('Trip');"
        "INSERT INTO messages (session_id, role, content) VALUES (1, 'user', 'one');"
        "INSERT INTO messages (session_id, role, content) VALUES (1, 'user', 'two');"
    )
    before.close()

    upgraded = get_connection(db_path)
    repository.update_exchange(upgraded, 1, 1, "one", "late")
    messages = repository.get_messages(upgraded, 1)
    assert [m["content"] for m in messages] == ["one", "late", "two"]
    upgraded.close()
