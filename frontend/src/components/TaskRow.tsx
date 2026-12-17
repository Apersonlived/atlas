import type { Task } from '../types/models'
import {
  daysFromToday,
  formatDue,
  formatMinutes,
  formatReminder,
} from '../utils/format'
import { CheckIcon } from './Icons'
import { PriorityLabel } from './PriorityLabel'
import { RowMenu } from './RowMenu'
import type { MenuItem } from './RowMenu'

interface TaskRowProps {
  task: Task
  projectName?: string | null
  onToggle: (task: Task) => void
  onEdit?: (task: Task) => void
  onDelete?: (task: Task) => void
  onAddSubtask?: (task: Task) => void
}

export function TaskRow({
  task,
  projectName,
  onToggle,
  onEdit,
  onDelete,
  onAddSubtask,
}: TaskRowProps) {
  const completed = task.status === 'Completed'
  const overdue =
    !completed && task.due_date !== null && daysFromToday(task.due_date) < 0
  const due = formatDue(task.due_date)
  const estimate = formatMinutes(task.effective_estimated_minutes)
  const reminder =
    task.reminder_enabled ? formatReminder(task.reminder_at) : ''

  const menuItems: MenuItem[] = []
  if (onAddSubtask && task.parent_task_id === null) {
    menuItems.push({
      label: 'Add subtask',
      onSelect: () => onAddSubtask(task),
    })
  }
  if (onEdit) {
    menuItems.push({ label: 'Edit task', onSelect: () => onEdit(task) })
  }
  if (onDelete) {
    menuItems.push({
      label: 'Delete task',
      onSelect: () => onDelete(task),
      danger: true,
    })
  }

  const rowClass = [
    'task-row',
    completed ? 'task-row--done' : '',
    task.parent_task_id !== null ? 'task-row--subtask' : '',
  ]
    .filter(Boolean)
    .join(' ')

  return (
    <div className={rowClass}>
      <label className="check">
        <input
          type="checkbox"
          checked={completed}
          onChange={() => onToggle(task)}
          aria-label={
            completed
              ? `Mark "${task.title}" as not complete`
              : `Mark "${task.title}" as complete`
          }
        />
        <span className="check__box" aria-hidden="true">
          <CheckIcon size={14} />
        </span>
      </label>

      <div className="task-row__body">
        <span className="task-row__title">{task.title}</span>
        <span className="task-row__meta">
          {projectName ? (
            <span className="task-row__project">{projectName}</span>
          ) : null}
          {due ? (
            <span
              className={
                overdue ? 'task-row__due task-row__due--overdue' : 'task-row__due'
              }
            >
              {due}
            </span>
          ) : null}
          {estimate ? <span>{estimate}</span> : null}
          {reminder ? (
            <span className="task-row__reminder">Reminder {reminder}</span>
          ) : null}
          {task.subtask_count > 0 ? (
            <span className="task-row__subtasks">
              {task.completed_subtask_count}/{task.subtask_count} subtasks
            </span>
          ) : null}
        </span>
      </div>

      <span className="task-row__priority">
        <PriorityLabel priority={task.priority} />
      </span>

      {menuItems.length > 0 ? (
        <RowMenu items={menuItems} label={`Actions for ${task.title}`} />
      ) : null}
    </div>
  )
}
