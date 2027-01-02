from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from groq import GroqError

from backend import groq_service, main
from backend.models import DEFAULT_MODEL, MODELS
from database.connection import get_connection


@pytest.fixture
def client(tmp_path, monkeypatch):
    path = tmp_path / "test.db"
    for module in (main, groq_service):
        monkeypatch.setattr(module, "get_connection", lambda: get_connection(path))
    return TestClient(main.app)


@pytest.fixture(autouse=True)
def create(monkeypatch):
    """Mocked model calls. Keeps the real .env out of tests."""
    monkeypatch.setattr(groq_service, "load_dotenv", lambda: None)
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    mock = MagicMock()
    monkeypatch.setattr(groq_service, "Groq", mock)
    monkeypatch.setattr(groq_service, "OpenAI", mock)
    call = mock.return_value.chat.completions.create
    call.return_value.choices[0].message.content = "hello"
    return call


def new_session(client):
    response = client.post("/sessions")
    assert response.status_code == 201
    return response.json()


def test_create_list_get(client):
    first = new_session(client)
    second = new_session(client)
    assert (first["system_prompt"], first["temperature"], first["max_tokens"]) == (
        "",
        0.7,
        1024,
    )
    assert client.get("/sessions").json() == [second, first]
    assert client.get(f"/sessions/{first['id']}").json() == first


def test_chat_and_history(client):
    url = f"/sessions/{new_session(client)['id']}"
    response = client.post(f"{url}/chat", json={"message": "hi"})
    assert response.json() == {"reply": "hello"}
    history = client.get(f"{url}/messages").json()
    assert [(m["role"], m["content"]) for m in history] == [
        ("user", "hi"),
        ("assistant", "hello"),
    ]
    assert client.get(url).json()["title"] == "hi"


def test_patch_changes_only_sent_fields(client):
    session = new_session(client)
    url = f"/sessions/{session['id']}"
    response = client.patch(f"{url}/settings", json={"system_prompt": "Be brief."})
    assert response.json() == {**session, "system_prompt": "Be brief."}
    response = client.patch(f"{url}/settings", json={"system_prompt": ""})
    assert response.json() == session
    assert client.patch(f"{url}/settings", json={}).json() == session


@pytest.mark.parametrize(
    "field, value, status",
    [
        ("temperature", 0, 200),
        ("temperature", 2, 200),
        ("temperature", -0.1, 422),
        ("temperature", 2.1, 422),
        ("max_tokens", 1, 200),
        ("max_tokens", 4096, 200),
        ("max_tokens", 0, 422),
        ("max_tokens", 4097, 422),
        ("system_prompt", None, 422),
        ("temperature", None, 422),
        ("max_tokens", None, 422),
    ],
)
def test_setting_limits(client, field, value, status):
    url = f"/sessions/{new_session(client)['id']}/settings"
    assert client.patch(url, json={field: value}).status_code == status


@pytest.mark.parametrize("message", ["", "   "])
def test_empty_message(client, create, message):
    url = f"/sessions/{new_session(client)['id']}/chat"
    assert client.post(url, json={"message": message}).status_code == 422
    create.assert_not_called()


@pytest.mark.parametrize(
    "method, path, body",
    [
        ("GET", "", None),
        ("GET", "/messages", None),
        ("PATCH", "/settings", {}),
        ("PATCH", "", {"title": "t"}),
        ("DELETE", "", None),
        ("POST", "/chat", {"message": "hi"}),
    ],
)
def test_unknown_session(client, method, path, body):
    response = client.request(method, f"/sessions/999{path}", json=body)
    assert response.status_code == 404


def test_groq_failure(client, create):
    create.side_effect = GroqError("boom")
    url = f"/sessions/{new_session(client)['id']}"
    assert client.post(f"{url}/chat", json={"message": "hi"}).status_code == 502
    history = client.get(f"{url}/messages").json()
    assert [(m["role"], m["content"]) for m in history] == [("user", "hi")]
    assert client.get(url).json()["title"] == "New chat"


def test_cors_allows_react(client):
    response = client.options(
        "/sessions",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


@pytest.mark.parametrize(
    "changes",
    [{"title": " Trip "}, {"pinned": True}, {"title": "Trip", "pinned": True}, {}],
)
def test_rename_and_pin(client, changes):
    session = new_session(client)
    url = f"/sessions/{session['id']}"
    expected = {**session, **changes}
    if "title" in changes:
        expected["title"] = "Trip"
    assert client.patch(url, json=changes).json() == expected
    assert client.get(url).json() == expected


@pytest.mark.parametrize(
    "changes", [{"title": ""}, {"title": "  "}, {"title": None}, {"pinned": None}]
)
def test_rejected_changes(client, changes):
    session = new_session(client)
    url = f"/sessions/{session['id']}"
    assert client.patch(url, json=changes).status_code == 422
    assert client.get(url).json() == session


def test_delete(client):
    url = f"/sessions/{new_session(client)['id']}"
    client.post(f"{url}/chat", json={"message": "hi"})
    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404
    assert client.get("/sessions").json() == []


def test_delete_during_chat(client, create):
    url = f"/sessions/{new_session(client)['id']}"

    def delete(**kwargs):
        client.delete(url)
        return create.return_value

    create.side_effect = delete
    assert client.post(f"{url}/chat", json={"message": "hi"}).status_code == 404


@pytest.mark.parametrize("method", ["PATCH", "DELETE"])
def test_cors_allows_changes(client, method):
    response = client.options(
        "/sessions/1",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": method,
        },
    )
    assert response.status_code == 200
    assert method in response.headers["access-control-allow-methods"]


def test_models(client):
    assert client.get("/models").json() == list(MODELS)
    assert new_session(client)["model"] == DEFAULT_MODEL


@pytest.mark.parametrize("model", MODELS)
def test_chosen_model_is_saved_and_used(client, create, model):
    url = f"/sessions/{new_session(client)['id']}"
    assert client.patch(f"{url}/settings", json={"model": model}).status_code == 200
    # Other settings leave the model alone.
    client.patch(f"{url}/settings", json={"temperature": 1})
    assert client.get(url).json()["model"] == model
    assert client.post(f"{url}/chat", json={"message": "hi"}).status_code == 200
    assert create.call_args.kwargs["model"] == model


@pytest.mark.parametrize("model", ["gpt-4o", "", None])
def test_unlisted_model_is_rejected(client, model):
    url = f"/sessions/{new_session(client)['id']}"
    assert client.patch(f"{url}/settings", json={"model": model}).status_code == 422
    assert client.get(url).json()["model"] == DEFAULT_MODEL


def test_replace(client):
    url = f"/sessions/{new_session(client)['id']}"
    client.post(f"{url}/chat", json={"message": "hi"})
    question = client.get(f"{url}/messages").json()[0]
    body = {"message": "edited", "replace_id": question["id"]}
    assert client.post(f"{url}/chat", json=body).json() == {"reply": "hello"}
    history = client.get(f"{url}/messages").json()
    assert [m["content"] for m in history] == ["edited", "hello"]


@pytest.mark.parametrize("target", ["other chat", "reply", "missing"])
def test_replace_rejects_wrong_message(client, create, target):
    url = f"/sessions/{new_session(client)['id']}"
    other = f"/sessions/{new_session(client)['id']}"
    for chat_url in (url, other):
        client.post(f"{chat_url}/chat", json={"message": "hi"})
    before = client.get(f"{url}/messages").json()
    replace_id = {
        "other chat": client.get(f"{other}/messages").json()[0]["id"],
        "reply": before[1]["id"],
        "missing": 999,
    }[target]
    create.reset_mock()
    body = {"message": "x", "replace_id": replace_id}
    assert client.post(f"{url}/chat", json=body).status_code == 404
    create.assert_not_called()
    assert client.get(f"{url}/messages").json() == before


def test_delete_during_replace(client, create):
    url = f"/sessions/{new_session(client)['id']}"
    client.post(f"{url}/chat", json={"message": "hi"})
    question = client.get(f"{url}/messages").json()[0]

    def delete(**kwargs):
        client.delete(url)
        # The new chat reuses the id and must not get the reply.
        new_session(client)
        return create.return_value

    create.side_effect = delete
    body = {"message": "hi", "replace_id": question["id"]}
    assert client.post(f"{url}/chat", json=body).status_code == 404
    assert client.get(f"{url}/messages").json() == []
