import { useEffect, useId, useRef, useState } from 'react'
import type { Task } from '../types/models'
import {
  daysFromToday,
  formatDue,
  formatMinutes,
  formatReminder,
} from '../utils/format'
import { CheckIcon, KebabIcon } from './Icons'
import { PriorityLabel } from './PriorityLabel'

interface TaskAction {
  label: string
  onSelect: () => void
  danger?: boolean
}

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
  const [actionsOpen, setActionsOpen] = useState(false)
  const actionsId = useId()
  const rowRef = useRef<HTMLDivElement>(null)
  const completed = task.status === 'Completed'
  const overdue =
    !completed && task.due_date !== null && daysFromToday(task.due_date) < 0
  const due = formatDue(task.due_date)
  const estimate = formatMinutes(task.effective_estimated_minutes)
  const reminder =
    task.reminder_enabled ? formatReminder(task.reminder_at) : ''

  useEffect(() => {
    if (!actionsOpen) {
      return
    }

    function handlePointer(event: MouseEvent) {
      if (rowRef.current && !rowRef.current.contains(event.target as Node)) {
        setActionsOpen(false)
      }
    }

    function handleKey(event: KeyboardEvent) {
      if (event.key === 'Escape') {
        setActionsOpen(false)
      }
    }

    document.addEventListener('mousedown', handlePointer)
    document.addEventListener('keydown', handleKey)
    return () => {
      document.removeEventListener('mousedown', handlePointer)
      document.removeEventListener('keydown', handleKey)
    }
  }, [actionsOpen])

  const actions: TaskAction[] = []
  if (onEdit) {
    actions.push({
      label: 'Edit task',
      onSelect: () => onEdit(task),
    })
  }
  if (onAddSubtask && task.parent_task_id === null) {
    actions.push({
      label: 'Add subtask',
      onSelect: () => onAddSubtask(task),
    })
  }
  if (onDelete) {
    actions.push({
      label: 'Delete task',
      onSelect: () => onDelete(task),
      danger: true,
    })
  }

  const rowClass = [
    'task-row',
    completed ? 'task-row--done' : '',
    task.parent_task_id !== null ? 'task-row--subtask' : '',
    actionsOpen ? 'task-row--actions-open' : '',
  ]
    .filter(Boolean)
    .join(' ')

  return (
    <div className={rowClass} ref={rowRef}>
      <div className="task-row__main">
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
                  overdue
                    ? 'task-row__due task-row__due--overdue'
                    : 'task-row__due'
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

        {actions.length > 0 ? (
          <button
            type="button"
            className={
              actionsOpen
                ? 'icon-button task-row__menu-toggle task-row__menu-toggle--open'
                : 'icon-button task-row__menu-toggle'
            }
            aria-expanded={actionsOpen}
            aria-controls={actionsId}
            aria-label={`Actions for ${task.title}`}
            onClick={() => setActionsOpen((current) => !current)}
          >
            <KebabIcon />
          </button>
        ) : null}
      </div>

      {actionsOpen && actions.length > 0 ? (
        <div
          className="task-row__actions"
          id={actionsId}
          role="group"
          aria-label={`Actions for ${task.title}`}
        >
          {actions.map((action) => (
            <button
              key={action.label}
              type="button"
              className={
                action.danger
                  ? 'btn btn--ghost btn--small task-row__action task-row__action--danger'
                  : 'btn btn--ghost btn--small task-row__action'
              }
              onClick={() => {
                setActionsOpen(false)
                action.onSelect()
              }}
            >
              {action.label}
            </button>
          ))}
        </div>
      ) : null}
    </div>
  )
}
