"""Project business logic, including the portfolio guard."""

from collections.abc import Iterable

from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Project, Task
from app.models.enums import Priority, ProjectStatus, TaskStatus
from app.schemas.project import ProjectCreate, ProjectSort, ProjectUpdate
from app.services import settings as settings_service


class ActiveProjectLimitError(Exception):
    """Raised when a new Active project would exceed the account's limit."""

    def __init__(self, active_count: int, limit: int) -> None:
        super().__init__(
            f"You already have {active_count} active projects, the limit of {limit}."
        )
        self.active_count = active_count
        self.limit = limit


async def list_projects(
    session: AsyncSession,
    user_id: int,
    *,
    status: ProjectStatus | None = None,
    priority: Priority | None = None,
    sort: ProjectSort = "recent",
) -> list[Project]:
    """Return the account's projects with the requested filters and order."""

    statement = select(Project).where(Project.user_id == user_id)

    if status is not None:
        statement = statement.where(Project.status == status)
    if priority is not None:
        statement = statement.where(Project.priority == priority)

    if sort == "target_date":
        statement = statement.order_by(
            Project.target_date.asc().nulls_last(), Project.updated_at.desc()
        )
    elif sort == "priority":
        priority_order = case(
            (Project.priority == Priority.HIGH, 0),
            (Project.priority == Priority.MEDIUM, 1),
            else_=2,
        )
        statement = statement.order_by(priority_order, Project.updated_at.desc())
    else:
        statement = statement.order_by(Project.updated_at.desc())

    return list((await session.scalars(statement)).all())


async def get_project(
    session: AsyncSession, user_id: int, project_id: int
) -> Project | None:
    """Return a project only when the account owns it."""

    return await session.scalar(
        select(Project).where(Project.id == project_id, Project.user_id == user_id)
    )


async def active_projects(
    session: AsyncSession, user_id: int
) -> list[Project]:
    """Return the account's Active projects, most recently updated first."""

    statement = (
        select(Project)
        .where(
            Project.user_id == user_id,
            Project.status == ProjectStatus.ACTIVE,
        )
        .order_by(Project.updated_at.desc())
    )
    return list((await session.scalars(statement)).all())


async def _active_project_count(session: AsyncSession, user_id: int) -> int:
    count = await session.scalar(
        select(func.count(Project.id)).where(
            Project.user_id == user_id,
            Project.status == ProjectStatus.ACTIVE,
        )
    )
    return int(count or 0)


async def _require_active_capacity(
    session: AsyncSession, user_id: int
) -> None:
    settings = await settings_service.get_commitment_settings(session, user_id)
    active_count = await _active_project_count(session, user_id)
    if active_count >= settings.active_project_limit:
        raise ActiveProjectLimitError(
            active_count, settings.active_project_limit
        )


async def guard_status(
    session: AsyncSession, user_id: int
) -> tuple[int, int, list[Project]]:
    """Return `(active_count, limit, active_projects)` for the guard."""

    settings = await settings_service.get_commitment_settings(session, user_id)
    active = await active_projects(session, user_id)
    return len(active), settings.active_project_limit, active


async def create_project(
    session: AsyncSession, user_id: int, payload: ProjectCreate
) -> Project:
    """Create a project for the account, guarding the Active limit."""

    data = payload.model_dump()
    if data["status"] == ProjectStatus.ACTIVE:
        await _require_active_capacity(session, user_id)

    project = Project(user_id=user_id, **data)
    session.add(project)
    await session.commit()
    await session.refresh(project)
    return project


async def update_project(
    session: AsyncSession, project: Project, payload: ProjectUpdate
) -> Project:
    """Apply the supplied fields to a project.

    Ordinary edits are never blocked. Moving a non-Active project into Active
    is guarded like starting a new Active commitment.
    """

    data = payload.model_dump(exclude_unset=True)
    if (
        data.get("status") == ProjectStatus.ACTIVE
        and project.status != ProjectStatus.ACTIVE
    ):
        await _require_active_capacity(session, project.user_id)

    for field, value in data.items():
        setattr(project, field, value)

    await session.commit()
    await session.refresh(project)
    return project


async def delete_project(session: AsyncSession, project: Project) -> None:
    """Delete a project.

    The foreign key sets its tasks' `project_id` to `NULL`, so they become
    standalone tasks rather than being deleted.
    """

    await session.delete(project)
    await session.commit()


async def task_counts(
    session: AsyncSession, user_id: int, project_ids: Iterable[int]
) -> dict[int, tuple[int, int]]:
    """Return `(total, completed)` task counts keyed by project id."""

    ids = list(project_ids)
    if not ids:
        return {}

    completed = func.count(Task.id).filter(Task.status == TaskStatus.COMPLETED)
    statement = (
        select(Task.project_id, func.count(Task.id), completed)
        .where(Task.user_id == user_id, Task.project_id.in_(ids))
        .group_by(Task.project_id)
    )
    rows = (await session.execute(statement)).all()
    return {
        project_id: (total, completed_count)
        for project_id, total, completed_count in rows
        if project_id is not None
    }
