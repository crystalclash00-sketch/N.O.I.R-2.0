"""Cross-account conversation isolation regression tests."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app import app
from backend.database import Base, get_db
from backend import models  # noqa: F401

ENGINE = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
SessionForTest = sessionmaker(bind=ENGINE, autoflush=False, autocommit=False)


@pytest.fixture()
def client():
    Base.metadata.create_all(bind=ENGINE)
    def override_db():
        db = SessionForTest()
        try:
            yield db
        finally:
            db.close()
    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=ENGINE)


def register_and_token(client, email):
    client.post("/api/user/register", json={"email": email, "password": "long-enough-password-123"})
    result = client.post("/api/user/login", json={"email": email, "password": "long-enough-password-123"})
    return result.json()["access_token"]


def test_conversations_are_private_between_accounts(client):
    token_a = register_and_token(client, "a@example.com")
    token_b = register_and_token(client, "b@example.com")
    headers_a = {"Authorization": f"Bearer {token_a}"}
    headers_b = {"Authorization": f"Bearer {token_b}"}

    created = client.post("/api/conversations", headers=headers_a, json={"title": "Private notes"})
    assert created.status_code == 201
    conversation_id = created.json()["id"]

    message = client.post(
        f"/api/conversations/{conversation_id}/messages",
        headers=headers_a,
        json={"role": "user", "content": "Only account A should see this"},
    )
    assert message.status_code == 201
    assert len(client.get("/api/conversations", headers=headers_a).json()) == 1
    assert client.get("/api/conversations", headers=headers_b).json() == []
    assert client.get(f"/api/conversations/{conversation_id}/messages", headers=headers_b).status_code == 404
    assert client.post(
        f"/api/conversations/{conversation_id}/messages",
        headers=headers_b,
        json={"role": "user", "content": "Cross-account attempt"},
    ).status_code == 404
