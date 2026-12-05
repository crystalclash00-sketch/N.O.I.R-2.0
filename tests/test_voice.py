"""Voice route configuration and authorization tests."""
from types import SimpleNamespace
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app import app
from backend.database import Base, get_db
from backend import models  # noqa: F401


@pytest.fixture()
def client(monkeypatch):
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


def test_voice_requires_authentication(client):
    result = client.post("/api/voice/speech", json={"text": "Hello"})
    assert result.status_code == 401


def test_voice_reports_missing_server_configuration(client, monkeypatch):
    import backend.routes.voice as voice_module
    monkeypatch.setattr(voice_module, "get_settings", lambda: SimpleNamespace(
        elevenlabs_api_key=None, elevenlabs_voice_id=None
    ))
    password = "long-enough-password-123"
    client.post("/api/user/register", json={"email": "voice@example.com", "password": password})
    token = client.post("/api/user/login", json={"email": "voice@example.com", "password": password}).json()["access_token"]
    result = client.post("/api/voice/speech", headers={"Authorization": f"Bearer {token}"}, json={"text": "Hello"})
    assert result.status_code == 503
