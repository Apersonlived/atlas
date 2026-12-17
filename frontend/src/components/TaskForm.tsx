import { useId, useMemo, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { PRIORITIES, TASK_STATUSES } from '../constants'
import { api, errorMessage } from '../services/api'
import type { Priority, Project, Task, TaskStatus } from '../types/models'

interface TaskFormProps {
  task?: Task
  projects: Project[]
  tasks?: Task[]
  defaultProjectId?: number
  defaultParentTaskId?: number
  onSaved: (task: Task) => void
  onCancel: () => void
}

function toLocalDateTimeInput(value: string | null | undefined): string {
  if (!value) {
    return ''
  }
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) {
    return ''
  }
  const pad = (part: number) => String(part).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(
    date.getDate(),
  )}T${pad(date.getHours())}:${pad(date.getMinutes())}`
}

export function TaskForm({
  task,
  projects,
  tasks = [],
  defaultProjectId,
  defaultParentTaskId,
  onSaved,
  onCancel,
}: TaskFormProps) {
  const titleId = useId()
  const descriptionId = useId()
  const projectId = useId()
  const parentId = useId()
  const statusId = useId()
  const priorityId = useId()
  const dueDateId = useId()
  const estimateId = useId()
  const reminderEnabledId = useId()
  const reminderAtId = useId()
  const titleRef = useRef<HTMLInputElement>(null)

  const [title, setTitle] = useState(task?.title ?? '')
  const [description, setDescription] = useState(task?.description ?? '')
  const [project, setProject] = useState(
    task?.project_id !== undefined && task?.project_id !== null
      ? String(task.project_id)
      : defaultProjectId !== undefined
        ? String(defaultProjectId)
        : '',
  )
  const [parentTaskId, setParentTaskId] = useState(
    task?.parent_task_id !== null && task?.parent_task_id !== undefined
      ? String(task.parent_task_id)
      : defaultParentTaskId !== undefined
        ? String(defaultParentTaskId)
        : '',
  )
  const [status, setStatus] = useState<TaskStatus>(task?.status ?? 'Todo')
  const [priority, setPriority] = useState<Priority>(
    task?.priority ?? 'Medium',
  )
  const [dueDate, setDueDate] = useState(task?.due_date ?? '')
  const [estimate, setEstimate] = useState(
    task?.estimated_minutes === null || task?.estimated_minutes === undefined
      ? ''
      : String(task.estimated_minutes),
  )
  const [reminderEnabled, setReminderEnabled] = useState(
    task?.reminder_enabled ?? false,
  )
  const [reminderAt, setReminderAt] = useState(
    toLocalDateTimeInput(task?.reminder_at),
  )
  const [titleError, setTitleError] = useState<string | null>(null)
  const [estimateError, setEstimateError] = useState<string | null>(null)
  const [reminderError, setReminderError] = useState<string | null>(null)
  const [formError, setFormError] = useState<string | null>(null)
  const [pending, setPending] = useState(false)

  const hasSubtasks = (task?.subtask_count ?? 0) > 0
  const parentTask =
    parentTaskId === ''
      ? null
      : tasks.find((candidate) => candidate.id === Number(parentTaskId)) ?? null

  // Subtasks live one level deep and inherit their parent's project, so only
  // top-level tasks can become a parent. Completed tasks are left out unless
  // one is already selected, so an existing subtask keeps its parent.
  const parentCandidates = useMemo(
    () =>
      tasks.filter(
        (candidate) =>
          candidate.parent_task_id === null &&
          candidate.id !== task?.id &&
          (candidate.status !== 'Completed' ||
            String(candidate.id) === parentTaskId),
      ),
    [tasks, task?.id, parentTaskId],
  )

  function handleParentChange(value: string) {
    setParentTaskId(value)
    if (value === '') {
      return
    }
    const selected = tasks.find((candidate) => candidate.id === Number(value))
    if (selected) {
      setProject(
        selected.project_id === null ? '' : String(selected.project_id),
      )
    }
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const trimmedTitle = title.trim()
    if (!trimmedTitle) {
      setTitleError('Give the task a title.')
      titleRef.current?.focus()
      return
    }

    let estimateValue: number | null = null
    if (estimate.trim() !== '') {
      estimateValue = Number(estimate)
      if (!Number.isInteger(estimateValue) || estimateValue < 1) {
        setEstimateError('Use a whole number of minutes.')
        return
      }
    }

    let reminderAtValue: string | null = null
    if (reminderEnabled) {
      if (reminderAt.trim() === '') {
        setReminderError('Set a reminder time or turn the reminder off.')
        return
      }
      const parsedReminder = new Date(reminderAt)
      if (Number.isNaN(parsedReminder.getTime())) {
        setReminderError('Enter a valid reminder time.')
        return
      }
      reminderAtValue = parsedReminder.toISOString()
    }

    setTitleError(null)
    setEstimateError(null)
    setReminderError(null)
    setFormError(null)
    setPending(true)

    const resolvedProjectId = parentTask
      ? parentTask.project_id
      : project === ''
        ? null
        : Number(project)

    const payload = {
      title: trimmedTitle,
      description: description.trim() === '' ? null : description.trim(),
      status,
      priority,
      project_id: resolvedProjectId,
      parent_task_id: parentTask ? parentTask.id : null,
      due_date: dueDate === '' ? null : dueDate,
      estimated_minutes: estimateValue,
      reminder_enabled: reminderEnabled,
      reminder_at: reminderAtValue,
    }

    try {
      const saved = task
        ? await api.updateTask(task.id, payload)
        : await api.createTask(payload)
      onSaved(saved)
    } catch (cause) {
      setFormError(errorMessage(cause))
      setPending(false)
    }
  }

  return (
    <form className="form" onSubmit={handleSubmit} noValidate>
      <div className="field">
        <label htmlFor={titleId}>Title</label>
        <input
          id={titleId}
          ref={titleRef}
          value={title}
          onChange={(event) => setTitle(event.target.value)}
          maxLength={200}
          required
          aria-invalid={titleError !== null}
          aria-describedby={titleError ? `${titleId}-error` : undefined}
        />
        {titleError ? (
          <p className="field__error" id={`${titleId}-error`} role="alert">
            {titleError}
          </p>
        ) : null}
      </div>

      <div className="field">
        <label htmlFor={descriptionId}>Description</label>
        <textarea
          id={descriptionId}
          value={description}
          onChange={(event) => setDescription(event.target.value)}
          rows={3}
        />
      </div>

      <div className="field">
        <label htmlFor={parentId}>Parent task</label>
        <select
          id={parentId}
          value={parentTaskId}
          onChange={(event) => handleParentChange(event.target.value)}
          disabled={hasSubtasks}
          aria-describedby={`${parentId}-hint`}
        >
          <option value="">No parent (top-level task)</option>
          {parentCandidates.map((item) => (
            <option key={item.id} value={item.id}>
              {item.title}
            </option>
          ))}
        </select>
        <p className="field__hint" id={`${parentId}-hint`}>
          {hasSubtasks
            ? 'This task has subtasks, so it stays a top-level task.'
            : 'Subtasks are one level deep and inherit their parent’s project.'}
        </p>
      </div>

      <div className="field">
        <label htmlFor={projectId}>Project</label>
        <select
          id={projectId}
          value={project}
          onChange={(event) => {
            setProject(event.target.value)
            setParentTaskId('')
          }}
          disabled={parentTask !== null}
        >
          <option value="">No project (standalone)</option>
          {projects.map((item) => (
            <option key={item.id} value={item.id}>
              {item.title}
            </option>
          ))}
        </select>
        {parentTask ? (
          <p className="field__hint">
            Inherited from the parent task so they stay together.
          </p>
        ) : null}
      </div>

      <div className="field-row">
        <div className="field">
          <label htmlFor={statusId}>Status</label>
          <select
            id={statusId}
            value={status}
            onChange={(event) => setStatus(event.target.value as TaskStatus)}
          >
            {TASK_STATUSES.map((value) => (
              <option key={value} value={value}>
                {value}
              </option>
            ))}
          </select>
        </div>
        <div className="field">
          <label htmlFor={priorityId}>Priority</label>
          <select
            id={priorityId}
            value={priority}
            onChange={(event) => setPriority(event.target.value as Priority)}
          >
            {PRIORITIES.map((value) => (
              <option key={value} value={value}>
                {value}
              </option>
            ))}
          </select>
        </div>
      </div>

      <div className="field-row">
        <div className="field">
          <label htmlFor={dueDateId}>Due date</label>
          <input
            id={dueDateId}
            type="date"
            value={dueDate}
            onChange={(event) => setDueDate(event.target.value)}
          />
        </div>
        <div className="field">
          <label htmlFor={estimateId}>Estimate (minutes)</label>
          <input
            id={estimateId}
            type="number"
            min={1}
            step={1}
            value={estimate}
            onChange={(event) => setEstimate(event.target.value)}
            aria-invalid={estimateError !== null}
            aria-describedby={
              estimateError ? `${estimateId}-error` : undefined
            }
          />
          {estimateError ? (
            <p className="field__error" id={`${estimateId}-error`} role="alert">
              {estimateError}
            </p>
          ) : null}
        </div>
      </div>

      <div className="field">
        <label className="check-field" htmlFor={reminderEnabledId}>
          <input
            id={reminderEnabledId}
            type="checkbox"
            checked={reminderEnabled}
            onChange={(event) => {
              setReminderEnabled(event.target.checked)
              setReminderError(null)
            }}
          />
          <span>Remind me about this task</span>
        </label>
        {reminderEnabled ? (
          <div className="field">
            <label htmlFor={reminderAtId}>Reminder time</label>
            <input
              id={reminderAtId}
              type="datetime-local"
              value={reminderAt}
              onChange={(event) => setReminderAt(event.target.value)}
              aria-invalid={reminderError !== null}
              aria-describedby={
                reminderError ? `${reminderAtId}-error` : undefined
              }
            />
            {reminderError ? (
              <p
                className="field__error"
                id={`${reminderAtId}-error`}
                role="alert"
              >
                {reminderError}
              </p>
            ) : null}
          </div>
        ) : null}
        <p className="field__hint">
          Reminders are opt-in, send a generic message without the task title,
          and are delivered through the channel in Settings.
        </p>
      </div>

      {formError ? (
        <p className="form-error" role="alert">
          {formError}
        </p>
      ) : null}

      <div className="form-actions">
        <button
          type="button"
          className="btn btn--ghost"
          onClick={onCancel}
          disabled={pending}
        >
          Cancel
        </button>
        <button type="submit" className="btn btn--primary" disabled={pending}>
          {pending ? 'Saving…' : task ? 'Save changes' : 'Create task'}
        </button>
      </div>
    </form>
  )
}
