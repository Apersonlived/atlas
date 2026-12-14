"""Project business logic."""

from collections.abc import Iterable

from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Project, Task
from app.models.enums import Priority, ProjectStatus, TaskStatus
from app.schemas.project import ProjectCreate, ProjectSort, ProjectUpdate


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


async def create_project(
    session: AsyncSession, user_id: int, payload: ProjectCreate
) -> Project:
    """Create a project for the account."""

    project = Project(user_id=user_id, **payload.model_dump())
    session.add(project)
    await session.commit()
    await session.refresh(project)
    return project


async def update_project(
    session: AsyncSession, project: Project, payload: ProjectUpdate
) -> Project:
    """Apply the supplied fields to a project."""

    for field, value in payload.model_dump(exclude_unset=True).items():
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
