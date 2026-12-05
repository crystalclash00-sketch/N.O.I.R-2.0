"""Validated server-side configuration for N.O.I.R. 2.0."""
from functools import lru_cache
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "development"
    noir_secret_key: str = "development-only-change-me"
    database_url: str = "sqlite:///./noir_dev.db"
    cors_origins: str = "http://localhost:5173,http://localhost:8000"
    access_token_minutes: int = Field(default=30, ge=5, le=1440)
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-2.5-flash"
    elevenlabs_api_key: str | None = None
    elevenlabs_voice_id: str | None = None
    google_client_id: str | None = None
    google_client_secret: str | None = None
    google_redirect_uri: str | None = None

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    @field_validator("app_env")
    @classmethod
    def normalize_environment(cls, value: str) -> str:
        value = value.strip().lower()
        if value not in {"development", "test", "production"}:
            raise ValueError("APP_ENV must be development, test, or production")
        return value

    def validate_production(self) -> None:
        if self.app_env == "production":
            if len(self.noir_secret_key) < 40 or self.noir_secret_key == "development-only-change-me":
                raise RuntimeError("Production requires a strong NOIR_SECRET_KEY (40+ characters).")
            if self.database_url.startswith("sqlite"):
                raise RuntimeError("Production requires a managed PostgreSQL DATABASE_URL.")
            if not self.cors_origins.strip():
                raise RuntimeError("Production requires explicit CORS_ORIGINS.")


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.validate_production()
    return settings
