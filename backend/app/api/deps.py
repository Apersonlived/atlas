"""Shared API dependencies."""

from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.db.session import get_session
from app.models import User
from app.services import auth as auth_service

CurrentSession = Annotated[AsyncSession, Depends(get_session)]


def get_app_settings(request: Request) -> Settings:
    """Return the settings bound to the running application."""

    return request.app.state.settings


AppSettings = Annotated[Settings, Depends(get_app_settings)]


async def get_current_user(
    session: CurrentSession, request: Request
) -> User:
    """Resolve the account from the session cookie.

    Every protected route depends on this; unauthenticated requests receive
    `401` before reaching a service.
    """

    settings: Settings = request.app.state.settings
    token = request.cookies.get(settings.session_cookie_name)
    user = await auth_service.resolve_session(
        session, token, secret=settings.session_secret
    )
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Please sign in to continue.",
        )
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
