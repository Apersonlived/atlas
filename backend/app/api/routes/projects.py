"""Project routes."""

from fastapi import APIRouter, HTTPException, Response

from app.api.deps import CurrentSession, CurrentUser
from app.api.serializers import task_read
from app.models import Project
from app.models.enums import Priority, ProjectStatus, TaskStatus
from app.schemas.project import (
    GuardProject,
    ProjectCreate,
    ProjectGuardRead,
    ProjectRead,
    ProjectSort,
    ProjectUpdate,
)
from app.schemas.task import TaskRead, TaskSort
from app.services import projects as project_service
from app.services import tasks as task_service
from app.services.projects import ActiveProjectLimitError

router = APIRouter(prefix="/projects", tags=["projects"])


def _read(
    project: Project, counts: dict[int, tuple[int, int]]
) -> ProjectRead:
    total, completed = counts.get(project.id, (0, 0))
    return ProjectRead.model_validate(project).model_copy(
        update={"task_count": total, "completed_task_count": completed}
    )


def _active_limit_error(error: ActiveProjectLimitError) -> HTTPException:
    return HTTPException(
        status_code=409,
        detail=(
            f"You already have {error.active_count} active projects — "
            f"your limit of {error.limit}. Archive or pause one, or "
            "start this as Planned."
        ),
    )


async def _owned_project_or_404(
    session: CurrentSession, user_id: int, project_id: int
) -> Project:
    project = await project_service.get_project(session, user_id, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    return project


@router.get("", response_model=list[ProjectRead])
async def list_projects(
    session: CurrentSession,
    current_user: CurrentUser,
    status: ProjectStatus | None = None,
    priority: Priority | None = None,
    sort: ProjectSort = "recent",
) -> list[ProjectRead]:
    """List the account's projects with optional filters."""

    projects = await project_service.list_projects(
        session, current_user.id, status=status, priority=priority, sort=sort
    )
    counts = await project_service.task_counts(
        session, current_user.id, [project.id for project in projects]
    )
    return [_read(project, counts) for project in projects]


@router.get("/guard", response_model=ProjectGuardRead)
async def get_guard(
    session: CurrentSession,
    current_user: CurrentUser,
) -> ProjectGuardRead:
    """Return whether the account can start another Active project."""

    active_count, limit, active = await project_service.guard_status(
        session, current_user.id
    )
    return ProjectGuardRead(
        active_count=active_count,
        limit=limit,
        at_limit=active_count >= limit,
        active_projects=[
            GuardProject.model_validate(project) for project in active
        ],
    )


@router.post("", response_model=ProjectRead, status_code=201)
async def create_project(
    payload: ProjectCreate,
    session: CurrentSession,
    current_user: CurrentUser,
) -> ProjectRead:
    """Create a project for the current account."""

    try:
        project = await project_service.create_project(
            session, current_user.id, payload
        )
    except ActiveProjectLimitError as exc:
        raise _active_limit_error(exc) from exc
    return _read(project, {})


@router.get("/{project_id}", response_model=ProjectRead)
async def get_project(
    project_id: int,
    session: CurrentSession,
    current_user: CurrentUser,
) -> ProjectRead:
    """Return one project owned by the current account."""

    project = await _owned_project_or_404(session, current_user.id, project_id)
    counts = await project_service.task_counts(
        session, current_user.id, [project.id]
    )
    return _read(project, counts)


@router.patch("/{project_id}", response_model=ProjectRead)
async def update_project(
    project_id: int,
    payload: ProjectUpdate,
    session: CurrentSession,
    current_user: CurrentUser,
) -> ProjectRead:
    """Update a project owned by the current account."""

    project = await _owned_project_or_404(session, current_user.id, project_id)
    try:
        project = await project_service.update_project(session, project, payload)
    except ActiveProjectLimitError as exc:
        raise _active_limit_error(exc) from exc
    counts = await project_service.task_counts(
        session, current_user.id, [project.id]
    )
    return _read(project, counts)


@router.delete("/{project_id}", status_code=204)
async def delete_project(
    project_id: int,
    session: CurrentSession,
    current_user: CurrentUser,
) -> Response:
    """Delete a project; its tasks become standalone tasks."""

    project = await _owned_project_or_404(session, current_user.id, project_id)
    await project_service.delete_project(session, project)
    return Response(status_code=204)


@router.get("/{project_id}/tasks", response_model=list[TaskRead])
async def list_project_tasks(
    project_id: int,
    session: CurrentSession,
    current_user: CurrentUser,
    status: TaskStatus | None = None,
    priority: Priority | None = None,
    sort: TaskSort = "created",
) -> list[TaskRead]:
    """Convenience route for the tasks inside one owned project."""

    project = await _owned_project_or_404(session, current_user.id, project_id)
    tasks = await task_service.list_tasks(
        session,
        current_user.id,
        status=status,
        priority=priority,
        project_id=project.id,
        sort=sort,
    )
    stats = await task_service.subtask_stats(
        session, current_user.id, [task.id for task in tasks]
    )
    return [task_read(task, stats) for task in tasks]
