"""Top-level API router."""

from fastapi import APIRouter

from app.api.routes import health, overview, plans, projects, settings, tasks

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(projects.router)
api_router.include_router(tasks.router)
api_router.include_router(plans.router)
api_router.include_router(overview.router)
api_router.include_router(settings.router)
