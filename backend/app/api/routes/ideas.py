"""Idea Inbox routes."""

from fastapi import APIRouter, HTTPException, Response, status

from app.api.deps import CurrentSession, CurrentUser
from app.models import Idea
from app.models.enums import IdeaStatus
from app.schemas.idea import IdeaCreate, IdeaRead, PromoteIdeaRequest
from app.services import ideas as idea_service
from app.services.ideas import IdeaStateError
from app.services.projects import ActiveProjectLimitError

router = APIRouter(prefix="/ideas", tags=["ideas"])


async def _owned_idea_or_404(
    session: CurrentSession, user_id: int, idea_id: int
) -> Idea:
    idea = await idea_service.get_idea(session, user_id, idea_id)
    if idea is None:
        raise HTTPException(status_code=404, detail="Idea not found.")
    return idea


@router.get("", response_model=list[IdeaRead])
async def list_ideas(
    session: CurrentSession,
    current_user: CurrentUser,
    status: IdeaStatus | None = None,
) -> list[IdeaRead]:
    """List the account's ideas, newest first."""

    ideas = await idea_service.list_ideas(
        session, current_user.id, status=status
    )
    return [IdeaRead.model_validate(idea) for idea in ideas]


@router.post("", response_model=IdeaRead, status_code=status.HTTP_201_CREATED)
async def create_idea(
    payload: IdeaCreate,
    session: CurrentSession,
    current_user: CurrentUser,
) -> IdeaRead:
    """Capture a new idea in the inbox."""

    idea = await idea_service.create_idea(session, current_user.id, payload)
    return IdeaRead.model_validate(idea)


@router.post("/{idea_id}/promote", response_model=IdeaRead)
async def promote_idea(
    idea_id: int,
    payload: PromoteIdeaRequest,
    session: CurrentSession,
    current_user: CurrentUser,
) -> IdeaRead:
    """Promote a parked idea into a linked project."""

    idea = await _owned_idea_or_404(session, current_user.id, idea_id)
    try:
        idea = await idea_service.promote_idea(session, idea, payload)
    except IdeaStateError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ActiveProjectLimitError as exc:
        raise HTTPException(
            status_code=409,
            detail=(
                f"You already have {exc.active_count} active projects — "
                f"your limit of {exc.limit}. Archive or pause one, or "
                "start this as Planned."
            ),
        ) from exc
    return IdeaRead.model_validate(idea)


@router.post("/{idea_id}/discard", response_model=IdeaRead)
async def discard_idea(
    idea_id: int,
    session: CurrentSession,
    current_user: CurrentUser,
) -> IdeaRead:
    """Discard a parked idea, keeping it in history."""

    idea = await _owned_idea_or_404(session, current_user.id, idea_id)
    try:
        idea = await idea_service.discard_idea(session, idea)
    except IdeaStateError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return IdeaRead.model_validate(idea)


@router.delete("/{idea_id}", status_code=status.HTTP_204_NO_CONTENT)
async def purge_idea(
    idea_id: int,
    session: CurrentSession,
    current_user: CurrentUser,
) -> Response:
    """Permanently delete an idea from the account."""

    idea = await _owned_idea_or_404(session, current_user.id, idea_id)
    await idea_service.purge_idea(session, idea)
    return Response(status_code=204)
