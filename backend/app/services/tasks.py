"""Task business logic, including one-level subtasks."""

from collections.abc import Iterable
from datetime import datetime, timezone

from sqlalchemy import case, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Project, Task
from app.models.enums import Priority, TaskStatus
from app.schemas.task import TaskCreate, TaskSort, TaskUpdate


class UnknownProjectError(Exception):
    """Raised when a task references a project the account does not own."""


class UnknownParentTaskError(Exception):
    """Raised when a task references a parent the account does not own."""


class InvalidSubtaskError(Exception):
    """Raised when a subtask would break the one-level rule."""


class InvalidReminderError(Exception):
    """Raised when a reminder is enabled without a delivery time."""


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


async def _require_owned_task(
    session: AsyncSession, user_id: int, task_id: int
) -> Task:
    task = await session.scalar(
        select(Task).where(Task.id == task_id, Task.user_id == user_id)
    )
    if task is None:
        raise UnknownParentTaskError
    return task


async def _subtask_count(session: AsyncSession, task_id: int) -> int:
    count = await session.scalar(
        select(func.count(Task.id)).where(Task.parent_task_id == task_id)
    )
    return int(count or 0)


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
    """Create a task, optionally inside a project or under a parent task."""

    data = payload.model_dump()
    if not data.get("reminder_enabled"):
        data["reminder_at"] = None
    parent_id = data.get("parent_task_id")

    if parent_id is not None:
        parent = await _require_owned_task(session, user_id, parent_id)
        if parent.parent_task_id is not None:
            raise InvalidSubtaskError("Subtasks cannot have subtasks.")
        # A subtask inherits its parent's project.
        data["project_id"] = parent.project_id
    elif data["project_id"] is not None:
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
    """Apply the supplied fields, maintaining completion and subtask rules."""

    data = payload.model_dump(exclude_unset=True)

    if "reminder_enabled" in data or "reminder_at" in data:
        enabled = data.get("reminder_enabled", task.reminder_enabled)
        if "reminder_at" in data:
            reminder_at = data["reminder_at"]
        else:
            reminder_at = task.reminder_at
        if not enabled:
            reminder_at = None
        elif reminder_at is None:
            raise InvalidReminderError(
                "Set a reminder time or turn the reminder off."
            )
        data["reminder_enabled"] = enabled
        data["reminder_at"] = reminder_at

    parent_supplied = "parent_task_id" in data
    new_parent_id = data.get("parent_task_id")

    if parent_supplied and new_parent_id is not None:
        parent = await _require_owned_task(session, user_id, new_parent_id)
        if parent.id == task.id:
            raise InvalidSubtaskError("A task cannot be its own parent.")
        if parent.parent_task_id is not None:
            raise InvalidSubtaskError("Subtasks cannot have subtasks.")
        if await _subtask_count(session, task.id) > 0:
            raise InvalidSubtaskError(
                "A task with subtasks cannot become a subtask."
            )
        data["project_id"] = parent.project_id
    elif data.get("project_id") is not None:
        await _require_owned_project(session, user_id, data["project_id"])

    project_supplied = "project_id" in data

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

    if project_supplied:
        # Subtasks inherit their parent's project.
        await session.execute(
            update(Task)
            .where(Task.parent_task_id == task.id)
            .values(project_id=data.get("project_id"))
        )

    await session.commit()
    await session.refresh(task)
    return task


async def delete_task(session: AsyncSession, task: Task) -> None:
    """Delete a task. The database cascades to its subtasks."""

    await session.delete(task)
    await session.commit()


async def subtask_stats(
    session: AsyncSession, user_id: int, parent_ids: Iterable[int]
) -> dict[int, tuple[int, int, int | None]]:
    """Return `(total, completed, estimate_sum)` keyed by parent task id."""

    ids = list(parent_ids)
    if not ids:
        return {}

    completed = func.count(Task.id).filter(Task.status == TaskStatus.COMPLETED)
    statement = (
        select(
            Task.parent_task_id,
            func.count(Task.id),
            completed,
            func.sum(Task.estimated_minutes),
        )
        .where(Task.user_id == user_id, Task.parent_task_id.in_(ids))
        .group_by(Task.parent_task_id)
    )
    rows = (await session.execute(statement)).all()
    return {
        parent_id: (int(total), int(completed_count), estimate_sum)
        for parent_id, total, completed_count, estimate_sum in rows
        if parent_id is not None
    }
