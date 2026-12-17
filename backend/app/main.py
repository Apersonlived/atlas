"""FastAPI application factory and entry point."""

import asyncio
import logging
import re
from contextlib import asynccontextmanager, suppress
from pathlib import Path
from typing import Any, AsyncIterator

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.router import api_router
from app.api.routes import health
from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)

# Paths that must never fall through to the single-page app.
_API_PREFIXES = ("api/", "health/")
_API_PATHS = {"health", "docs", "redoc", "openapi.json"}

_FEED_PATH = re.compile(r"(/api/calendar/feed/)[^/\s?\"']+(\.ics)")
_TELEGRAM_PATH = re.compile(r"(api\.telegram\.org/bot)[^/\s?\"']+")


def _redact_text(value: str) -> str:
    return _TELEGRAM_PATH.sub(
        r"\1[redacted]", _FEED_PATH.sub(r"\1[redacted]\2", value)
    )


class _RedactSecretsFilter(logging.Filter):
    """Keep feed tokens and bot tokens out of access and HTTP client logs."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.args, tuple):
            record.args = tuple(
                _redact_text(arg) if isinstance(arg, str) else arg
                for arg in record.args
            )
        elif isinstance(record.args, dict):
            record.args = {
                key: _redact_text(value) if isinstance(value, str) else value
                for key, value in record.args.items()
            }
        if isinstance(record.msg, str):
            record.msg = _redact_text(record.msg)
        return True


def _install_log_redaction() -> None:
    for name in ("uvicorn.access", "uvicorn.error", "httpx"):
        target = logging.getLogger(name)
        if not any(
            isinstance(item, _RedactSecretsFilter) for item in target.filters
        ):
            target.addFilter(_RedactSecretsFilter())


def _register_frontend(application: FastAPI, directory: Path) -> None:
    """Serve the built SPA with a history fallback for client-side routes."""

    index_file = directory / "index.html"
    assets_dir = directory / "assets"
    if assets_dir.is_dir():
        application.mount(
            "/assets", StaticFiles(directory=assets_dir), name="assets"
        )

    root = directory.resolve()

    @application.get("/{full_path:path}", include_in_schema=False)
    async def serve_frontend(full_path: str) -> FileResponse:
        if full_path in _API_PATHS or full_path.startswith(_API_PREFIXES):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Not found."
            )

        candidate = (directory / full_path).resolve()
        if full_path and candidate.is_relative_to(root) and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(index_file)


def _lifespan(resolved: Settings):
    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        scheduler_task: asyncio.Task[Any] | None = None
        if (
            resolved.notification_scheduler_enabled
            and resolved.environment != "test"
        ):
            from app.services.notifications import run_notification_scheduler

            scheduler_task = asyncio.create_task(
                run_notification_scheduler(resolved)
            )
        try:
            yield
        finally:
            if scheduler_task is not None:
                scheduler_task.cancel()
                with suppress(asyncio.CancelledError):
                    await scheduler_task

    return lifespan


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the FastAPI application.

    Passing settings explicitly keeps the factory usable in tests without
    relying on process-wide environment state.
    """

    _install_log_redaction()
    resolved = settings or get_settings()
    application = FastAPI(
        title=resolved.app_name,
        version=resolved.app_version,
        debug=resolved.debug,
        lifespan=_lifespan(resolved),
    )
    application.state.settings = resolved
    application.add_middleware(
        CORSMiddleware,
        allow_origins=[resolved.frontend_origin],
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Accept", "Content-Type"],
    )
    application.include_router(health.router)
    application.include_router(api_router, prefix="/api")

    if resolved.static_dir is not None:
        if (resolved.static_dir / "index.html").is_file():
            _register_frontend(application, resolved.static_dir)
        else:
            logger.warning(
                "STATIC_DIR is set but %s has no index.html; "
                "skipping frontend serving.",
                resolved.static_dir,
            )

    return application


app = create_app()
