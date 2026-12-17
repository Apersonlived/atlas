"""Focus session and interruption routes."""

from fastapi import APIRouter, HTTPException, Query, status
from fastapi.responses import JSONResponse

from app.api.deps import CurrentSession, CurrentUser
from app.models import FocusSession
from app.models.enums import FocusSessionStatus
from app.schemas.focus import (
    FocusEndRequest,
    FocusInterruptionCreate,
    FocusInterruptionRead,
    FocusSessionRead,
    FocusSessionStart,
)
from app.services import focus as focus_service
from app.services.focus import (
    ActiveSessionExistsError,
    FocusSessionStateError,
    UnknownFocusTaskError,
)

router = APIRouter(prefix="/focus-sessions", tags=["focus"])


async def _owned_session_or_404(
    session: CurrentSession, user_id: int, session_id: int
) -> FocusSession:
    focus = await focus_service.get_session(session, user_id, session_id)
    if focus is None:
        raise HTTPException(status_code=404, detail="Focus session not found.")
    return focus


def _serialize(focus: FocusSession) -> FocusSessionRead:
    return focus_service.serialize_session(focus)


@router.get("/active", response_model=FocusSessionRead | None)
async def get_active_session(
    session: CurrentSession,
    current_user: CurrentUser,
) -> FocusSessionRead | None:
    """Return the server-persisted open session for the account, if any."""

    focus = await focus_service.get_active_session(session, current_user.id)
    return _serialize(focus) if focus is not None else None


@router.get("", response_model=list[FocusSessionRead])
async def list_sessions(
    session: CurrentSession,
    current_user: CurrentUser,
    status_filter: FocusSessionStatus | None = Query(default=None, alias="status"),
    task_id: int | None = Query(default=None, gt=0),
    limit: int = Query(default=50, ge=1, le=200),
) -> list[FocusSessionRead]:
    """List the account's focus sessions, newest first."""

    rows = await focus_service.list_sessions(
        session,
        current_user.id,
        status=status_filter,
        task_id=task_id,
        limit=limit,
    )
    return [_serialize(row) for row in rows]


@router.post(
    "", response_model=FocusSessionRead, status_code=status.HTTP_201_CREATED
)
async def start_session(
    payload: FocusSessionStart,
    session: CurrentSession,
    current_user: CurrentUser,
) -> FocusSessionRead | JSONResponse:
    """Start a task-linked focus session, optionally with a planned duration."""

    try:
        focus = await focus_service.start_session(
            session, current_user.id, payload
        )
    except UnknownFocusTaskError as exc:
        raise HTTPException(status_code=404, detail="Task not found.") from exc
    except ActiveSessionExistsError as exc:
        content: dict[str, object] = {
            "detail": (
                "You already have an active focus session. Finish or abandon "
                "it before starting another."
            )
        }
        if exc.existing is not None:
            content["active_session"] = _serialize(exc.existing).model_dump(
                mode="json"
            )
        return JSONResponse(status_code=409, content=content)
    return _serialize(focus)


@router.get("/{session_id}", response_model=FocusSessionRead)
async def get_session(
    session_id: int,
    session: CurrentSession,
    current_user: CurrentUser,
) -> FocusSessionRead:
    """Return one owned focus session and its interruptions."""

    focus = await _owned_session_or_404(session, current_user.id, session_id)
    return _serialize(focus)


@router.post("/{session_id}/pause", response_model=FocusSessionRead)
async def pause_session(
    session_id: int,
    session: CurrentSession,
    current_user: CurrentUser,
) -> FocusSessionRead:
    """Pause an active session."""

    focus = await _owned_session_or_404(session, current_user.id, session_id)
    try:
        focus = await focus_service.pause_session(session, focus)
    except FocusSessionStateError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return _serialize(focus)


@router.post("/{session_id}/resume", response_model=FocusSessionRead)
async def resume_session(
    session_id: int,
    session: CurrentSession,
    current_user: CurrentUser,
) -> FocusSessionRead:
    """Resume a paused session."""

    focus = await _owned_session_or_404(session, current_user.id, session_id)
    try:
        focus = await focus_service.resume_session(session, focus)
    except FocusSessionStateError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return _serialize(focus)


@router.post("/{session_id}/finish", response_model=FocusSessionRead)
async def finish_session(
    session_id: int,
    session: CurrentSession,
    current_user: CurrentUser,
    payload: FocusEndRequest | None = None,
) -> FocusSessionRead:
    """Complete a session and store its actual focus duration."""

    focus = await _owned_session_or_404(session, current_user.id, session_id)
    try:
        focus = await focus_service.finish_session(session, focus, payload)
    except FocusSessionStateError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return _serialize(focus)


@router.post("/{session_id}/abandon", response_model=FocusSessionRead)
async def abandon_session(
    session_id: int,
    session: CurrentSession,
    current_user: CurrentUser,
    payload: FocusEndRequest | None = None,
) -> FocusSessionRead:
    """End a session without counting it as completed work."""

    focus = await _owned_session_or_404(session, current_user.id, session_id)
    try:
        focus = await focus_service.abandon_session(session, focus, payload)
    except FocusSessionStateError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return _serialize(focus)


@router.post(
    "/{session_id}/interruptions",
    response_model=FocusInterruptionRead,
    status_code=status.HTTP_201_CREATED,
)
async def record_interruption(
    session_id: int,
    payload: FocusInterruptionCreate,
    session: CurrentSession,
    current_user: CurrentUser,
) -> FocusInterruptionRead:
    """Record an interruption while the session is open."""

    focus = await _owned_session_or_404(session, current_user.id, session_id)
    try:
        interruption = await focus_service.record_interruption(
            session, focus, payload
        )
    except FocusSessionStateError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return FocusInterruptionRead.model_validate(interruption)


@router.get(
    "/{session_id}/interruptions",
    response_model=list[FocusInterruptionRead],
)
async def list_interruptions(
    session_id: int,
    session: CurrentSession,
    current_user: CurrentUser,
) -> list[FocusInterruptionRead]:
    """List one owned session's interruptions."""

    await _owned_session_or_404(session, current_user.id, session_id)
    rows = await focus_service.list_interruptions(
        session, current_user.id, session_id
    )
    return [FocusInterruptionRead.model_validate(row) for row in rows]
