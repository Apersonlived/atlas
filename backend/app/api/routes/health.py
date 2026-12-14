"""Health endpoints."""

import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.session import get_session
from app.schemas.health import DatabaseHealthResponse, HealthResponse

logger = logging.getLogger(__name__)

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """Return a lightweight liveness response that does not touch the database."""

    settings = get_settings()
    return HealthResponse(app=settings.app_name, version=settings.app_version)


@router.get(
    "/health/db",
    response_model=DatabaseHealthResponse,
    responses={503: {"description": "Database unavailable"}},
)
async def health_db(
    session: AsyncSession = Depends(get_session),
) -> DatabaseHealthResponse:
    """Check that the database accepts a trivial query."""

    try:
        await session.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        logger.warning("Database health check failed (%s).", exc.__class__.__name__)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is unavailable.",
        ) from exc

    return DatabaseHealthResponse()
