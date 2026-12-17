"""Top-level API router.

Business routes are mounted under `/api` so the production build can serve the
React application from the same origin. `/health` stays at the root because
hosting platforms probe it directly.
"""

from fastapi import APIRouter

from app.api.routes import (
    auth,
    calendar,
    export,
    focus,
    ideas,
    notifications,
    overview,
    plans,
    projects,
    reflections,
    settings,
    tasks,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(calendar.router)
api_router.include_router(export.router)
api_router.include_router(focus.router)
api_router.include_router(ideas.router)
api_router.include_router(notifications.router)
api_router.include_router(projects.router)
api_router.include_router(reflections.router)
api_router.include_router(tasks.router)
api_router.include_router(plans.router)
api_router.include_router(overview.router)
api_router.include_router(settings.router)
