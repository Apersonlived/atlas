"""Authentication routes."""

from fastapi import APIRouter, HTTPException, Request, Response, status

from app.api.deps import AppSettings, CurrentSession, CurrentUser
from app.core.config import Settings
from app.core.security import normalize_email, verify_password
from app.schemas.auth import (
    AccountRead,
    DeleteAccountRequest,
    LoginRequest,
    RegisterRequest,
)
from app.services import auth as auth_service
from app.services import rate_limit
from app.services.auth import EmailAlreadyRegisteredError, InvalidInviteCodeError

router = APIRouter(prefix="/auth", tags=["auth"])


def _client_ip(request: Request) -> str:
    if request.client is None:
        return "unknown"
    return request.client.host


def _enforce_limit(key: str, limit: int, window_seconds: int) -> None:
    retry_after = rate_limit.consume(key, limit, window_seconds)
    if retry_after:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many attempts. Please wait a moment and try again.",
            headers={"Retry-After": str(retry_after)},
        )


def _set_session_cookie(response: Response, token: str, settings: Settings) -> None:
    response.set_cookie(
        key=settings.session_cookie_name,
        value=token,
        max_age=settings.session_lifetime_days * 24 * 60 * 60,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
        path="/",
    )


def _clear_session_cookie(response: Response, settings: Settings) -> None:
    response.delete_cookie(
        key=settings.session_cookie_name,
        path="/",
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
    )


@router.post(
    "/register", response_model=AccountRead, status_code=status.HTTP_201_CREATED
)
async def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    session: CurrentSession,
    settings: AppSettings,
) -> AccountRead:
    """Create an account and sign it in."""

    _enforce_limit(
        f"register:{_client_ip(request)}",
        settings.register_rate_limit,
        settings.register_rate_window_minutes * 60,
    )

    try:
        user = await auth_service.register_user(
            session,
            email=str(payload.email),
            password=payload.password.get_secret_value(),
            invite_code=payload.invite_code,
            required_invite_code=settings.registration_invite_code,
        )
    except InvalidInviteCodeError:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="That invite code is not valid.",
        ) from None
    except EmailAlreadyRegisteredError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with that email already exists.",
        ) from None

    token = await auth_service.create_session(
        session,
        user,
        secret=settings.session_secret,
        lifetime_days=settings.session_lifetime_days,
    )
    _set_session_cookie(response, token, settings)
    return AccountRead.model_validate(user)


@router.post("/login", response_model=AccountRead)
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    session: CurrentSession,
    settings: AppSettings,
) -> AccountRead:
    """Sign in with email and password."""

    ip = _client_ip(request)
    email = normalize_email(str(payload.email))
    window = settings.login_rate_window_minutes * 60
    _enforce_limit(f"login-ip:{ip}", settings.login_ip_rate_limit, window)
    _enforce_limit(f"login:{ip}:{email}", settings.login_rate_limit, window)

    user = await auth_service.authenticate(
        session,
        email=email,
        password=payload.password.get_secret_value(),
    )
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email or password is incorrect.",
        )

    previous = request.cookies.get(settings.session_cookie_name)
    if previous:
        await auth_service.revoke_session(
            session, previous, secret=settings.session_secret
        )

    token = await auth_service.create_session(
        session,
        user,
        secret=settings.session_secret,
        lifetime_days=settings.session_lifetime_days,
    )
    _set_session_cookie(response, token, settings)
    return AccountRead.model_validate(user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    request: Request,
    response: Response,
    session: CurrentSession,
    settings: AppSettings,
) -> None:
    """Sign out and clear the session cookie."""

    token = request.cookies.get(settings.session_cookie_name)
    await auth_service.revoke_session(session, token, secret=settings.session_secret)
    _clear_session_cookie(response, settings)


@router.get("/me", response_model=AccountRead)
async def current_account(current_user: CurrentUser) -> AccountRead:
    """Return the signed-in account."""

    return AccountRead.model_validate(current_user)


@router.delete("/account", status_code=status.HTTP_204_NO_CONTENT)
async def delete_account(
    payload: DeleteAccountRequest,
    response: Response,
    session: CurrentSession,
    current_user: CurrentUser,
    settings: AppSettings,
) -> None:
    """Permanently delete the account and everything it owns."""

    if normalize_email(payload.email) != current_user.email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Type the signed-in email to confirm.",
        )
    if not verify_password(
        payload.password.get_secret_value(), current_user.password_hash
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="That password is not correct.",
        )

    await auth_service.delete_account(session, current_user)
    _clear_session_cookie(response, settings)
