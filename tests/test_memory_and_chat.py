"""Memory privacy and chat persistence tests."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app import app
from backend.database import Base, get_db
from backend import models  # noqa: F401


@pytest.fixture()
def client():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    testing_session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)

    def override_db():
        db = testing_session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def token_for(client, email):
    password = "long-enough-password-123"
    assert client.post("/api/user/register", json={"email": email, "password": password}).status_code == 201
    result = client.post("/api/user/login", json={"email": email, "password": password})
    return result.json()["access_token"]


def test_memory_is_private_and_can_be_deleted(client):
    token_a = token_for(client, "memory-a@example.com")
    token_b = token_for(client, "memory-b@example.com")
    headers_a = {"Authorization": f"Bearer {token_a}"}
    headers_b = {"Authorization": f"Bearer {token_b}"}

    created = client.post("/api/memory", headers=headers_a, json={
        "category": "preference", "content": "Please reply in Bangla when I write Bangla."
    })
    assert created.status_code == 201
    memory_id = created.json()["id"]
    assert len(client.get("/api/memory", headers=headers_a).json()) == 1
    assert client.get("/api/memory", headers=headers_b).json() == []
    assert client.delete(f"/api/memory/{memory_id}", headers=headers_b).status_code == 404
    assert client.patch(f"/api/memory/{memory_id}", headers=headers_b, json={
        "category": "note", "content": "unauthorized change"
    }).status_code == 404
    assert client.delete(f"/api/memory/{memory_id}", headers=headers_a).status_code == 204
    assert client.get("/api/memory", headers=headers_a).json() == []


def test_chat_persists_user_and_assistant_messages(client, monkeypatch):
    import backend.routes.chat as chat_module

    async def fake_generate(history, memory):
        assert history[-1]["role"] == "user"
        assert history[-1]["content"] == "Hello N.O.I.R."
        return "Hello. How can I help?"

    monkeypatch.setattr(chat_module, "generate_reply", fake_generate)
    token = token_for(client, "chat@example.com")
    headers = {"Authorization": f"Bearer {token}"}
    response = client.post("/api/chat", headers=headers, json={"message": "Hello N.O.I.R."})
    assert response.status_code == 200
    body = response.json()
    assert body["reply"] == "Hello. How can I help?"
    messages = client.get(f"/api/conversations/{body['conversation_id']}/messages", headers=headers)
    assert [item["role"] for item in messages.json()] == ["user", "assistant"]
