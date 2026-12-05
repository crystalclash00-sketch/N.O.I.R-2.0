"""N.O.I.R. 2.0 API entry point."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .config import get_settings
from .database import Base, engine
from . import models  # noqa: F401 - registers SQLAlchemy models
from .routes.users import router as users_router
from .routes.conversations import router as conversations_router
from .routes.memory import router as memory_router
from .routes.chat import router as chat_router
from .routes.voice import router as voice_router

settings = get_settings()
app = FastAPI(
    title="N.O.I.R. 2.0 API",
    version="2.0.0",
    description="Cloud-first, multi-user personal AI assistant API.",
    docs_url="/docs" if settings.app_env != "production" else None,
    redoc_url=None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.cors_origins.split(",") if origin.strip()],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(users_router)
app.include_router(conversations_router)
app.include_router(memory_router)
app.include_router(chat_router)
app.include_router(voice_router)


@app.on_event("startup")
def initialize_development_database() -> None:
    # Development bootstrap only. Production schema changes must use migrations.
    if settings.app_env in {"development", "test"}:
        Base.metadata.create_all(bind=engine)


@app.get("/health", tags=["operations"])
def health() -> dict[str, str]:
    """Liveness only; does not claim that providers or database are connected."""
    return {"status": "ok", "service": "N.O.I.R. 2.0", "environment": settings.app_env}


@app.get("/api/status", tags=["operations"])
def api_status() -> dict[str, object]:
    """Report server-side integration configuration presence, never secret values."""
    return {
        "service": "N.O.I.R. 2.0",
        "providers": {
            "gemini_configured": bool(settings.gemini_api_key),
            "elevenlabs_configured": bool(settings.elevenlabs_api_key and settings.elevenlabs_voice_id),
            "google_oauth_configured": bool(settings.google_client_id and settings.google_client_secret),
        },
        "note": "Configuration presence is not a connectivity or functionality test.",
    }
