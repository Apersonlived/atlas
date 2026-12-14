"""Shared API dependencies."""

from typing import Annotated

from fastapi import Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.session import get_session
from app.models import User

CurrentSession = Annotated[AsyncSession, Depends(get_session)]


async def get_current_user(session: CurrentSession) -> User:
    """Resolve the account that owns this request.

    Milestone 1 has no login flow, so the bootstrap account is the current
    account. Milestone 3 replaces this dependency with session-cookie auth.
    """

    settings = get_settings()
    email = settings.bootstrap_email.strip().lower()
    user = await session.scalar(select(User).where(User.email == email))
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="The bootstrap account is not initialized. Run the bootstrap command.",
        )
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
