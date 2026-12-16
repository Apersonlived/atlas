"""Account registration, login, and server-side session handling."""

import secrets
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    hash_password,
    hash_session_token,
    normalize_email,
    verify_password,
)
from app.models import Session, User


class EmailAlreadyRegisteredError(Exception):
    """Raised when an account with the same email already exists."""


class InvalidInviteCodeError(Exception):
    """Raised when registration requires an invite code and it is wrong."""


async def register_user(
    session: AsyncSession,
    *,
    email: str,
    password: str,
    invite_code: str | None,
    required_invite_code: str | None,
) -> User:
    """Create an account, enforcing the optional invite code."""

    required = (required_invite_code or "").strip()
    if required and not secrets.compare_digest(
        (invite_code or "").strip(), required
    ):
        raise InvalidInviteCodeError

    normalized = normalize_email(email)
    existing = await session.scalar(select(User.id).where(User.email == normalized))
    if existing is not None:
        raise EmailAlreadyRegisteredError

    user = User(email=normalized, password_hash=hash_password(password))
    session.add(user)
    try:
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        raise EmailAlreadyRegisteredError from exc
    await session.refresh(user)
    return user


async def authenticate(
    session: AsyncSession, *, email: str, password: str
) -> User | None:
    """Return the account for valid credentials, otherwise `None`."""

    normalized = normalize_email(email)
    user = await session.scalar(select(User).where(User.email == normalized))
    if user is None:
        # Still run one hash verification so timing does not reveal accounts.
        verify_password(password, None)
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user


async def create_session(
    session: AsyncSession,
    user: User,
    *,
    secret: str,
    lifetime_days: int,
) -> str:
    """Create a server-side session and return the raw cookie token."""

    token = secrets.token_urlsafe(32)
    row = Session(
        user_id=user.id,
        token_hash=hash_session_token(token, secret),
        expires_at=datetime.now(UTC) + timedelta(days=lifetime_days),
    )
    session.add(row)
    await session.commit()
    return token


async def resolve_session(
    session: AsyncSession, token: str | None, *, secret: str
) -> User | None:
    """Return the account for a live session token, cleaning up expired ones."""

    if not token:
        return None

    row = await session.scalar(
        select(Session).where(Session.token_hash == hash_session_token(token, secret))
    )
    if row is None:
        return None

    if row.expires_at <= datetime.now(UTC):
        await session.delete(row)
        await session.commit()
        return None

    return await session.get(User, row.user_id)


async def revoke_session(session: AsyncSession, token: str | None, *, secret: str) -> None:
    """Delete the session identified by a cookie token, if any."""

    if not token:
        return
    await session.execute(
        delete(Session).where(
            Session.token_hash == hash_session_token(token, secret)
        )
    )
    await session.commit()


async def revoke_all_sessions(session: AsyncSession, user_id: int) -> None:
    """Sign the account out everywhere."""

    await session.execute(delete(Session).where(Session.user_id == user_id))
    await session.commit()


async def set_password(session: AsyncSession, email: str, password: str) -> bool:
    """Reset an account password from the CLI and revoke its sessions."""

    normalized = normalize_email(email)
    user = await session.scalar(select(User).where(User.email == normalized))
    if user is None:
        return False

    user.password_hash = hash_password(password)
    await session.execute(delete(Session).where(Session.user_id == user.id))
    await session.commit()
    return True


async def delete_account(session: AsyncSession, user: User) -> None:
    """Delete the account; database cascades remove every row it owns."""

    await session.delete(user)
    await session.commit()
