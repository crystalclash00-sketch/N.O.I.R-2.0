"""N.O.I.R. 2.0 API entry point. Initial secure-service scaffold."""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "development"
    noir_secret_key: str = "development-only-change-me"
    cors_origins: str = "http://localhost:5173,http://localhost:8000"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
app = FastAPI(
    title="N.O.I.R. 2.0 API",
    version="2.0.0",
    description="Cloud-first, multi-user personal AI assistant API.",
    docs_url="/docs" if settings.app_env == "development" else None,
    redoc_url=None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.cors_origins.split(",") if origin.strip()],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.get("/health", tags=["operations"])
async def health() -> dict[str, str]:
    """Liveness only; does not claim that providers or database are connected."""
    return {"status": "ok", "service": "N.O.I.R. 2.0", "environment": settings.app_env}


@app.get("/api/status", tags=["operations"])
async def api_status() -> dict[str, object]:
    """Report configured integration presence without exposing secret values."""
    return {
        "service": "N.O.I.R. 2.0",
        "providers": {
            "gemini_configured": bool(__import__("os").getenv("GEMINI_API_KEY")),
            "elevenlabs_configured": bool(__import__("os").getenv("ELEVENLABS_API_KEY")),
            "google_oauth_configured": bool(
                __import__("os").getenv("GOOGLE_CLIENT_ID")
                and __import__("os").getenv("GOOGLE_CLIENT_SECRET")
            ),
        },
        "note": "Configuration presence is not a connectivity or functionality test.",
    }
