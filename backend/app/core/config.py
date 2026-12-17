"""Application configuration loaded from environment variables and `.env`."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """Runtime settings.

    Values come from environment variables first, then the repository `.env`.
    Secrets are never defaulted; `DATABASE_URL` must be provided.
    """

    model_config = SettingsConfigDict(
        env_file=REPO_ROOT / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "ATLAS"
    app_version: str = "0.1.0"
    environment: Literal["development", "test", "production"] = "development"
    debug: bool = False

    database_url: str

    backend_port: int = 8000
    frontend_port: int = 5173
    frontend_origin: str = "http://localhost:5173"

    # When set, FastAPI serves the built frontend from this directory so a
    # single-origin deployment needs only one web service.
    static_dir: Path | None = None

    # Kept for the CLI that seeds the local bootstrap account.
    bootstrap_email: str = "owner@atlas.local"

    # Authentication
    session_secret: str = Field(min_length=16)
    session_cookie_name: str = "atlas_session"
    session_lifetime_days: int = Field(default=14, ge=1, le=365)
    session_cookie_secure: bool | None = None
    registration_invite_code: str | None = None

    # Login and registration limits (per process, in memory).
    login_rate_limit: int = Field(default=10, ge=1)
    login_ip_rate_limit: int = Field(default=30, ge=1)
    login_rate_window_minutes: int = Field(default=15, ge=1)
    register_rate_limit: int = Field(default=5, ge=1)
    register_rate_window_minutes: int = Field(default=60, ge=1)

    # Calendar and notifications (Milestone 5). Never log these values.
    calendar_feed_secret: str | None = Field(default=None, min_length=16)
    public_base_url: str | None = None
    render_external_url: str | None = None

    notification_dispatch_secret: str | None = Field(
        default=None, min_length=16
    )
    ntfy_server: str = "https://ntfy.sh"
    ntfy_topic: str | None = None
    telegram_bot_token: str | None = None
    telegram_chat_id: str | None = None
    notification_send_timeout_seconds: float = Field(
        default=10, gt=0, le=60
    )
    notification_scheduler_enabled: bool = True
    notification_scheduler_interval_seconds: int = Field(
        default=60, ge=5, le=3600
    )

    @property
    def cookie_secure(self) -> bool:
        """Mark cookies Secure in production unless configured explicitly."""

        if self.session_cookie_secure is not None:
            return self.session_cookie_secure
        return self.environment == "production"

    @property
    def resolved_public_base_url(self) -> str:
        """Return the public origin used when building subscription URLs."""

        configured = self.public_base_url or self.render_external_url
        if configured:
            return configured.rstrip("/")
        return ""


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide settings instance."""

    return Settings()
