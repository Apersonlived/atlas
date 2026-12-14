"""Application configuration loaded from environment variables and `.env`."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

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

    # Milestone 1 uses a bootstrap account instead of a login flow.
    bootstrap_email: str = "owner@atlas.local"


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide settings instance."""

    return Settings()
