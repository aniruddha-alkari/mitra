from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from groq import GroqError

from backend import groq_service, main
from database.connection import get_connection


@pytest.fixture
def client(tmp_path, monkeypatch):
    path = tmp_path / "test.db"
    for module in (main, groq_service):
        monkeypatch.setattr(module, "get_connection", lambda: get_connection(path))
    return TestClient(main.app)


@pytest.fixture(autouse=True)
def create(monkeypatch):
    """Mocked Groq call. Keeps the real .env out of tests."""
    monkeypatch.setattr(groq_service, "load_dotenv", lambda: None)
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setenv("GROQ_MODEL", "test-model")
    mock = MagicMock()
    monkeypatch.setattr(groq_service, "Groq", mock)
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
    assert client.get(f"{url}/messages").json() == []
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
