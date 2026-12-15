"""Response serializers shared by route modules."""

from app.models import Task
from app.schemas.task import TaskRead


def task_read(
    task: Task, stats: dict[int, tuple[int, int, int | None]]
) -> TaskRead:
    """Attach derived subtask progress to a task response."""

    total, completed, estimate_sum = stats.get(task.id, (0, 0, None))
    effective = estimate_sum if total > 0 else task.estimated_minutes
    return TaskRead.model_validate(task).model_copy(
        update={
            "subtask_count": total,
            "completed_subtask_count": completed,
            "effective_estimated_minutes": effective,
        }
    )
