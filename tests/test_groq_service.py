from unittest.mock import MagicMock

import groq as groq_sdk
import httpx
import openai
import pytest
from groq import GroqError

from backend import groq_service
from backend.models import DEFAULT_MODEL, MODELS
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
    mock = MagicMock()
    monkeypatch.setattr(groq_service, "Groq", mock)
    return mock


@pytest.fixture
def gemini(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-key")
    mock = MagicMock()
    monkeypatch.setattr(groq_service, "OpenAI", mock)
    return mock


def new_chat(conn, model):
    session_id = repository.create_session(conn)["id"]
    repository.update_session_settings(
        conn, session_id, "New chat", "", 0.7, 1024, model
    )
    return session_id


def contents(conn, session_id):
    return [m["content"] for m in repository.get_messages(conn, session_id)]


def set_reply(groq, content):
    create = groq.return_value.chat.completions.create
    create.return_value.choices[0].message.content = content
    return create


def test_sends_history_and_settings_and_saves(groq, conn):
    session_id = repository.create_session(conn)["id"]
    repository.update_session_settings(conn, session_id, "t", "Be brief.", 0.2, 256, DEFAULT_MODEL)
    repository.add_message(conn, session_id, "user", "hi")
    repository.add_message(conn, session_id, "assistant", "hello")
    create = set_reply(groq, "fine")

    assert groq_service.get_reply(session_id, "how are you?") == "fine"

    groq.assert_called_once_with(api_key="test-key")
    create.assert_called_once_with(
        model=DEFAULT_MODEL,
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
def test_failed_call_keeps_only_the_question(groq, conn, error, content):
    session_id = repository.create_session(conn)["id"]
    set_reply(groq, content).side_effect = error
    with pytest.raises(RuntimeError, match=DEFAULT_MODEL):
        groq_service.get_reply(session_id, "hi")
    assert contents(conn, session_id) == ["hi"]


@pytest.mark.parametrize(
    "model, name",
    [(DEFAULT_MODEL, "GROQ_API_KEY"), ("gemini-3.8-flash", "GEMINI_API_KEY")],
)
def test_missing_key(groq, gemini, conn, monkeypatch, model, name):
    session_id = new_chat(conn, model)
    monkeypatch.delenv(name)
    with pytest.raises(RuntimeError, match=name):
        groq_service.get_reply(session_id, "hi")
    groq.assert_not_called()
    gemini.assert_not_called()


@pytest.mark.parametrize("model", [m for m, p in MODELS.items() if p == "gemini"])
def test_gemini_call(groq, gemini, conn, model):
    session_id = new_chat(conn, model)
    create = set_reply(gemini, "fine")
    assert groq_service.get_reply(session_id, "hi") == "fine"
    gemini.assert_called_once_with(
        api_key="gemini-key",
        base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
    )
    create.assert_called_once_with(
        model=model,
        messages=[{"role": "user", "content": "hi"}],
        temperature=0.7,
        max_completion_tokens=1024,
        reasoning_effort="low",
    )
    groq.assert_not_called()


@pytest.mark.parametrize("model", [m for m, p in MODELS.items() if p == "groq"])
def test_groq_models_use_groq_key(groq, gemini, conn, model):
    session_id = new_chat(conn, model)
    create = set_reply(groq, "fine")
    assert groq_service.get_reply(session_id, "hi") == "fine"
    groq.assert_called_once_with(api_key="test-key")
    assert create.call_args.kwargs["model"] == model
    assert "reasoning_effort" not in create.call_args.kwargs
    gemini.assert_not_called()


@pytest.mark.parametrize(
    "content",
    ["<think>\nhmm\n</think>\n\nfine", "<think>a</think>fi<think>b</think>ne"],
)
def test_thinking_is_not_shown_or_saved(groq, conn, content):
    session_id = new_chat(conn, "qwen/qwen3.8-27b")
    set_reply(groq, content)
    assert groq_service.get_reply(session_id, "hi") == "fine"
    assert repository.get_messages(conn, session_id)[-1]["content"] == "fine"


@pytest.mark.parametrize("content", ["<think>hmm</think>", "<think>cut off"])
def test_only_thinking_is_an_empty_reply(groq, conn, content):
    session_id = new_chat(conn, "qwen/qwen3.8-27b")
    set_reply(groq, content)
    with pytest.raises(RuntimeError, match="Empty reply"):
        groq_service.get_reply(session_id, "hi")
    assert contents(conn, session_id) == ["hi"]


@pytest.mark.parametrize(
    "model, error_class",
    [
        (DEFAULT_MODEL, groq_sdk.RateLimitError),
        ("gemini-3.8-flash", openai.RateLimitError),
    ],
)
def test_limit_reached_does_not_switch(groq, gemini, conn, model, error_class):
    session_id = new_chat(conn, model)
    response = httpx.Response(429, request=httpx.Request("POST", "http://test"))
    used, other = (groq, gemini) if model == DEFAULT_MODEL else (gemini, groq)
    set_reply(used, "x").side_effect = error_class("slow", response=response, body=None)
    with pytest.raises(RuntimeError, match="Limit reached"):
        groq_service.get_reply(session_id, "hi")
    other.assert_not_called()
    assert contents(conn, session_id) == ["hi"]


@pytest.mark.parametrize(
    "content, error", [(None, None), ("x", openai.OpenAIError("boom"))]
)
def test_failed_gemini_call_keeps_only_the_question(gemini, groq, conn, content, error):
    session_id = new_chat(conn, "gemini-3.8-flash")
    set_reply(gemini, content).side_effect = error
    with pytest.raises(RuntimeError, match="gemini-3.8-flash"):
        groq_service.get_reply(session_id, "hi")
    assert contents(conn, session_id) == ["hi"]


def test_unlisted_saved_model(groq, gemini, conn):
    session_id = new_chat(conn, "retired-model")
    with pytest.raises(RuntimeError, match="not available"):
        groq_service.get_reply(session_id, "hi")
    groq.assert_not_called()
    gemini.assert_not_called()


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
        repository.update_session_settings(conn, session_id, "New chat", "new", 1.5, 99, DEFAULT_MODEL)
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


def test_question_is_saved_before_the_call(groq, conn):
    session_id = repository.create_session(conn)["id"]
    create = set_reply(groq, "ok")
    seen = []

    def look(**kwargs):
        seen.extend(contents(conn, session_id))
        return create.return_value

    create.side_effect = look
    groq_service.get_reply(session_id, "hi")
    assert seen == ["hi"]


def two_exchanges(groq, conn):
    session_id = repository.create_session(conn)["id"]
    create = set_reply(groq, "ok")
    groq_service.get_reply(session_id, "one")
    groq_service.get_reply(session_id, "two")
    return session_id, create, repository.get_messages(conn, session_id)


def test_replace_changes_only_that_exchange(groq, conn):
    session_id, create, saved = two_exchanges(groq, conn)
    set_reply(groq, "new")
    assert groq_service.get_reply(session_id, "edited", saved[0]["id"]) == "new"
    assert create.call_args.kwargs["messages"] == [{"role": "user", "content": "edited"}]
    assert repository.get_messages(conn, session_id) == [
        {**saved[0], "content": "edited"},
        {**saved[1], "content": "new"},
        *saved[2:],
    ]


def test_late_reply_goes_directly_below_its_message(groq, conn):
    session_id = repository.create_session(conn)["id"]
    create = set_reply(groq, "ok")
    create.side_effect = GroqError("boom")
    with pytest.raises(RuntimeError):
        groq_service.get_reply(session_id, "one")
    create.side_effect = None
    groq_service.get_reply(session_id, "two")
    saved = repository.get_messages(conn, session_id)

    set_reply(groq, "late")
    groq_service.get_reply(session_id, "one", saved[0]["id"])

    assert contents(conn, session_id) == ["one", "late", "two", "ok"]
    after = repository.get_messages(conn, session_id)
    assert [after[0], *after[2:]] == saved


def test_failed_replace_keeps_the_chat(groq, conn):
    session_id, create, saved = two_exchanges(groq, conn)
    create.side_effect = GroqError("boom")
    with pytest.raises(RuntimeError):
        groq_service.get_reply(session_id, "edited", saved[0]["id"])
    assert repository.get_messages(conn, session_id) == saved


def test_title_is_set_when_a_failed_first_message_is_resent(groq, conn):
    session_id = repository.create_session(conn)["id"]
    create = set_reply(groq, "ok")
    create.side_effect = GroqError("boom")
    with pytest.raises(RuntimeError):
        groq_service.get_reply(session_id, "hi")
    create.side_effect = None
    question = repository.get_messages(conn, session_id)[0]
    groq_service.get_reply(session_id, "hi", question["id"])
    assert contents(conn, session_id) == ["hi", "ok"]
    assert repository.get_session(conn, session_id)["title"] == "hi"
