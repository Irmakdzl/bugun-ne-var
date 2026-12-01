import os
import secrets
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Local development secret is persisted outside of version control so that
# tokens stay valid across restarts. Production must provide SECRET_KEY via env.
_DEV_SECRET_FILE = Path(__file__).resolve().parents[2] / ".dev_secret_key"
_PLACEHOLDER_SECRETS = {"change-me-in-production", "your_secret_key_here", "your-secret-key-here", "changeme", "secret"}
_PLACEHOLDER_API_KEYS = {"your_api_key_here", "your-api-key-here", "your_api_key", "changeme", "change-me"}


def _dev_secret() -> str:
    try:
        if _DEV_SECRET_FILE.exists():
            cached = _DEV_SECRET_FILE.read_text(encoding="utf-8").strip()
            if cached:
                return cached
        key = secrets.token_urlsafe(48)
        _DEV_SECRET_FILE.write_text(key, encoding="utf-8")
        return key
    except OSError:
        # Read-only filesystem: ephemeral key is still safe for the process.
        return secrets.token_urlsafe(48)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "BugunNeVar"
    app_env: str = "development"
    secret_key: str = Field(default_factory=_dev_secret)
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 10080

    database_url: str = "sqlite:///./bugun_ne_var.db"

    ticketmaster_api_key: str = ""
    ticketmaster_base_url: str = "https://app.ticketmaster.com/discovery/v2"

    frontend_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    events_cache_ttl_seconds: int = 600
    geocode_cache_ttl_seconds: int = 86400

    @field_validator("frontend_origins")
    @classmethod
    def strip_origins(cls, v: str) -> str:
        return v.strip()

    @field_validator("secret_key")
    @classmethod
    def validate_secret(cls, v: str, info):
        value = (v or "").strip()
        env_name = str(info.data.get("app_env") or os.getenv("APP_ENV") or "development").lower()
        if env_name == "production" and value.lower() in _PLACEHOLDER_SECRETS:
            raise ValueError("SECRET_KEY must be set to a strong value in production")
        if not value or value.lower() in _PLACEHOLDER_SECRETS:
            return _dev_secret()
        return value

    @field_validator("ticketmaster_api_key")
    @classmethod
    def validate_api_key(cls, v: str) -> str:
        value = (v or "").strip()
        if value.lower() in _PLACEHOLDER_API_KEYS:
            return ""
        return value

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.frontend_origins.split(",") if o.strip()]


settings = Settings()
