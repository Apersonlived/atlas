"""Task business logic."""

from datetime import datetime, timezone

from sqlalchemy import case, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Project, Task
from app.models.enums import Priority, TaskStatus
from app.schemas.task import TaskCreate, TaskSort, TaskUpdate


class UnknownProjectError(Exception):
    """Raised when a task references a project the account does not own."""


def _now() -> datetime:
    return datetime.now(timezone.utc)


async def _require_owned_project(
    session: AsyncSession, user_id: int, project_id: int
) -> None:
    owned_id = await session.scalar(
        select(Project.id).where(
            Project.id == project_id, Project.user_id == user_id
        )
    )
    if owned_id is None:
        raise UnknownProjectError


async def list_tasks(
    session: AsyncSession,
    user_id: int,
    *,
    status: TaskStatus | None = None,
    priority: Priority | None = None,
    project_id: int | None = None,
    standalone: bool = False,
    sort: TaskSort = "created",
) -> list[Task]:
    """Return the account's tasks with the requested filters and order."""

    statement = select(Task).where(Task.user_id == user_id)

    if status is not None:
        statement = statement.where(Task.status == status)
    if priority is not None:
        statement = statement.where(Task.priority == priority)
    if project_id is not None:
        statement = statement.where(Task.project_id == project_id)
    if standalone:
        statement = statement.where(Task.project_id.is_(None))

    priority_order = case(
        (Task.priority == Priority.HIGH, 0),
        (Task.priority == Priority.MEDIUM, 1),
        else_=2,
    )

    if sort == "due_date":
        statement = statement.order_by(
            Task.due_date.asc().nulls_last(),
            priority_order,
            Task.created_at.desc(),
        )
    elif sort == "priority":
        statement = statement.order_by(
            priority_order,
            Task.due_date.asc().nulls_last(),
            Task.created_at.desc(),
        )
    else:
        statement = statement.order_by(Task.created_at.desc())

    return list((await session.scalars(statement)).all())


async def get_task(
    session: AsyncSession, user_id: int, task_id: int
) -> Task | None:
    """Return a task only when the account owns it."""

    return await session.scalar(
        select(Task).where(Task.id == task_id, Task.user_id == user_id)
    )


async def create_task(
    session: AsyncSession, user_id: int, payload: TaskCreate
) -> Task:
    """Create a task, optionally inside one of the account's projects."""

    data = payload.model_dump()
    if data["project_id"] is not None:
        await _require_owned_project(session, user_id, data["project_id"])

    task = Task(user_id=user_id, **data)
    if task.status == TaskStatus.COMPLETED:
        task.completed_at = _now()

    session.add(task)
    await session.commit()
    await session.refresh(task)
    return task


async def update_task(
    session: AsyncSession, user_id: int, task: Task, payload: TaskUpdate
) -> Task:
    """Apply the supplied fields to a task, maintaining `completed_at`."""

    data = payload.model_dump(exclude_unset=True)

    if data.get("project_id") is not None:
        await _require_owned_project(session, user_id, data["project_id"])

    new_status = data.get("status")
    if new_status is not None:
        if new_status == TaskStatus.COMPLETED:
            if task.status != TaskStatus.COMPLETED:
                task.completed_at = _now()
        else:
            task.completed_at = None
        task.status = new_status

    for field, value in data.items():
        if field == "status":
            continue
        setattr(task, field, value)

    await session.commit()
    await session.refresh(task)
    return task


async def delete_task(session: AsyncSession, task: Task) -> None:
    """Delete a task. The database cascades to its subtasks."""

    await session.delete(task)
    await session.commit()
