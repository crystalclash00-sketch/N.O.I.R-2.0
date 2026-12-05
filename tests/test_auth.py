"""Authentication API regression tests."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app import app
from backend.database import Base, get_db
from backend import models  # noqa: F401

TEST_ENGINE = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSession = sessionmaker(bind=TEST_ENGINE, autoflush=False, autocommit=False)


@pytest.fixture()
def client():
    Base.metadata.create_all(bind=TEST_ENGINE)

    def override_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=TEST_ENGINE)


def test_register_login_and_me(client):
    registered = client.post("/api/user/register", json={
        "email": "Test.User@example.com",
        "password": "a-long-test-password-123",
    })
    assert registered.status_code == 201
    assert registered.json()["email"] == "test.user@example.com"
    assert "password_hash" not in registered.json()

    login = client.post("/api/user/login", json={
        "email": "test.user@example.com",
        "password": "a-long-test-password-123",
    })
    assert login.status_code == 200
    token = login.json()["access_token"]
    assert "password" not in login.json()["user"]

    me = client.get("/api/user/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "test.user@example.com"


def test_duplicate_registration_and_invalid_login(client):
    body = {"email": "person@example.com", "password": "a-long-test-password-123"}
    assert client.post("/api/user/register", json=body).status_code == 201
    assert client.post("/api/user/register", json=body).status_code == 409
    bad = client.post("/api/user/login", json={
        "email": body["email"], "password": "incorrect-password",
    })
    assert bad.status_code == 401


def test_me_requires_valid_token(client):
    assert client.get("/api/user/me").status_code == 401
    assert client.get("/api/user/me", headers={"Authorization": "Bearer invalid"}).status_code == 401


def test_password_policy(client):
    response = client.post("/api/user/register", json={
        "email": "short@example.com", "password": "short",
    })
    assert response.status_code == 422
