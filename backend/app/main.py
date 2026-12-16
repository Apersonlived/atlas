"""FastAPI application factory and entry point."""

import logging
from pathlib import Path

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


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the FastAPI application.

    Passing settings explicitly keeps the factory usable in tests without
    relying on process-wide environment state.
    """

    resolved = settings or get_settings()
    application = FastAPI(
        title=resolved.app_name,
        version=resolved.app_version,
        debug=resolved.debug,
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
