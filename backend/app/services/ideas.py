"""Idea Inbox business logic."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Idea, Project
from app.models.enums import IdeaStatus, ProjectStatus
from app.schemas.idea import IdeaCreate, PromoteIdeaRequest
from app.services import projects as project_service


class IdeaStateError(Exception):
    """Raised when an idea's current status does not allow the action."""


async def list_ideas(
    session: AsyncSession,
    user_id: int,
    *,
    status: IdeaStatus | None = None,
) -> list[Idea]:
    """Return the account's ideas, newest first, optionally filtered."""

    statement = select(Idea).where(Idea.user_id == user_id)
    if status is not None:
        statement = statement.where(Idea.status == status)
    statement = statement.order_by(Idea.created_at.desc(), Idea.id.desc())
    return list((await session.scalars(statement)).all())


async def get_idea(
    session: AsyncSession, user_id: int, idea_id: int
) -> Idea | None:
    """Return an idea only when the account owns it."""

    return await session.scalar(
        select(Idea).where(Idea.id == idea_id, Idea.user_id == user_id)
    )


async def create_idea(
    session: AsyncSession, user_id: int, payload: IdeaCreate
) -> Idea:
    """Capture a new parked idea."""

    idea = Idea(
        user_id=user_id,
        title=payload.title,
        note=payload.note,
        status=IdeaStatus.PARKED,
    )
    session.add(idea)
    await session.commit()
    await session.refresh(idea)
    return idea


async def promote_idea(
    session: AsyncSession,
    idea: Idea,
    payload: PromoteIdeaRequest,
) -> Idea:
    """Create a project from a parked idea and link the two."""

    if idea.status != IdeaStatus.PARKED:
        raise IdeaStateError("Only parked ideas can be promoted.")

    if payload.status == ProjectStatus.ACTIVE:
        await project_service.require_active_capacity(session, idea.user_id)

    project = Project(
        user_id=idea.user_id,
        title=idea.title,
        description=idea.note,
        status=payload.status,
        priority=payload.priority,
    )
    session.add(project)
    await session.flush()

    idea.project_id = project.id
    idea.status = IdeaStatus.PROMOTED
    await session.commit()
    await session.refresh(idea)
    return idea


async def discard_idea(session: AsyncSession, idea: Idea) -> Idea:
    """Move a parked idea to discarded history without deleting it."""

    if idea.status == IdeaStatus.PROMOTED:
        raise IdeaStateError("Promoted ideas cannot be discarded.")
    if idea.status == IdeaStatus.DISCARDED:
        return idea

    idea.status = IdeaStatus.DISCARDED
    await session.commit()
    await session.refresh(idea)
    return idea


async def purge_idea(session: AsyncSession, idea: Idea) -> None:
    """Permanently delete an idea. A promoted project is left untouched."""

    await session.delete(idea)
    await session.commit()
