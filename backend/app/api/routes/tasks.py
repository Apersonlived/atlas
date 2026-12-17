"""Task routes."""

from fastapi import APIRouter, HTTPException, Response

from app.api.deps import CurrentSession, CurrentUser
from app.api.serializers import task_read
from app.models import Task
from app.models.enums import Priority, TaskStatus
from app.schemas.task import TaskCreate, TaskRead, TaskSort, TaskUpdate
from app.services import tasks as task_service
from app.services.tasks import (
    InvalidReminderError,
    InvalidSubtaskError,
    UnknownParentTaskError,
    UnknownProjectError,
)

router = APIRouter(prefix="/tasks", tags=["tasks"])


async def _owned_task_or_404(
    session: CurrentSession, user_id: int, task_id: int
) -> Task:
    task = await task_service.get_task(session, user_id, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found.")
    return task


def _unknown_project() -> HTTPException:
    return HTTPException(
        status_code=422,
        detail="Project not found for this account.",
    )


def _unknown_parent() -> HTTPException:
    return HTTPException(
        status_code=422,
        detail="Parent task not found for this account.",
    )


@router.get("", response_model=list[TaskRead])
async def list_tasks(
    session: CurrentSession,
    current_user: CurrentUser,
    status: TaskStatus | None = None,
    priority: Priority | None = None,
    project_id: int | None = None,
    standalone: bool = False,
    sort: TaskSort = "created",
) -> list[TaskRead]:
    """List the account's tasks with optional filters."""

    if standalone and project_id is not None:
        raise HTTPException(
            status_code=422,
            detail="Use either project_id or standalone, not both.",
        )

    tasks = await task_service.list_tasks(
        session,
        current_user.id,
        status=status,
        priority=priority,
        project_id=project_id,
        standalone=standalone,
        sort=sort,
    )
    stats = await task_service.subtask_stats(
        session, current_user.id, [task.id for task in tasks]
    )
    return [task_read(task, stats) for task in tasks]


@router.post("", response_model=TaskRead, status_code=201)
async def create_task(
    payload: TaskCreate,
    session: CurrentSession,
    current_user: CurrentUser,
) -> TaskRead:
    """Create a task, optionally inside an owned project or under a parent."""

    try:
        task = await task_service.create_task(session, current_user.id, payload)
    except UnknownProjectError as exc:
        raise _unknown_project() from exc
    except UnknownParentTaskError as exc:
        raise _unknown_parent() from exc
    except InvalidSubtaskError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except InvalidReminderError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    stats = await task_service.subtask_stats(
        session, current_user.id, [task.id]
    )
    return task_read(task, stats)


@router.get("/{task_id}", response_model=TaskRead)
async def get_task(
    task_id: int,
    session: CurrentSession,
    current_user: CurrentUser,
) -> TaskRead:
    """Return one task owned by the current account."""

    task = await _owned_task_or_404(session, current_user.id, task_id)
    stats = await task_service.subtask_stats(
        session, current_user.id, [task.id]
    )
    return task_read(task, stats)


@router.patch("/{task_id}", response_model=TaskRead)
async def update_task(
    task_id: int,
    payload: TaskUpdate,
    session: CurrentSession,
    current_user: CurrentUser,
) -> TaskRead:
    """Update a task owned by the current account."""

    task = await _owned_task_or_404(session, current_user.id, task_id)
    try:
        task = await task_service.update_task(
            session, current_user.id, task, payload
        )
    except UnknownProjectError as exc:
        raise _unknown_project() from exc
    except UnknownParentTaskError as exc:
        raise _unknown_parent() from exc
    except InvalidSubtaskError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except InvalidReminderError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    stats = await task_service.subtask_stats(
        session, current_user.id, [task.id]
    )
    return task_read(task, stats)


@router.delete("/{task_id}", status_code=204)
async def delete_task(
    task_id: int,
    session: CurrentSession,
    current_user: CurrentUser,
) -> Response:
    """Delete a task and its subtasks."""

    task = await _owned_task_or_404(session, current_user.id, task_id)
    await task_service.delete_task(session, task)
    return Response(status_code=204)
