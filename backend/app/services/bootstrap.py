"""Bootstrap account creation for Milestone 1.

Authentication replaces this in Milestone 3, but every row is owned by an
account from the start.
"""

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import User


async def ensure_bootstrap_user(session: AsyncSession, email: str) -> User:
    """Return the bootstrap account, creating it if needed."""

    normalized = email.strip().lower()
    user = await session.scalar(select(User).where(User.email == normalized))
    if user is not None:
        return user

    user = User(email=normalized)
    session.add(user)
    try:
        await session.commit()
    except IntegrityError:
        # A concurrent bootstrap created the account first; use that row.
        await session.rollback()
        user = await session.scalar(select(User).where(User.email == normalized))
        if user is None:
            raise
        return user

    await session.refresh(user)
    return user
