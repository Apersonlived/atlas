"""Health endpoints."""

from fastapi import APIRouter

from app.core.config import get_settings
from app.schemas.health import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """Return a lightweight liveness response that does not touch the database."""

    settings = get_settings()
    return HealthResponse(app=settings.app_name, version=settings.app_version)
