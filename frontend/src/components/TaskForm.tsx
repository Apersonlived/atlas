import { useId, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { PRIORITIES, TASK_STATUSES } from '../constants'
import { api, errorMessage } from '../services/api'
import type { Priority, Project, Task, TaskStatus } from '../types/models'

interface TaskFormProps {
  task?: Task
  projects: Project[]
  defaultProjectId?: number
  onSaved: (task: Task) => void
  onCancel: () => void
}

export function TaskForm({
  task,
  projects,
  defaultProjectId,
  onSaved,
  onCancel,
}: TaskFormProps) {
  const titleId = useId()
  const descriptionId = useId()
  const projectId = useId()
  const statusId = useId()
  const priorityId = useId()
  const dueDateId = useId()
  const estimateId = useId()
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
  const [titleError, setTitleError] = useState<string | null>(null)
  const [estimateError, setEstimateError] = useState<string | null>(null)
  const [formError, setFormError] = useState<string | null>(null)
  const [pending, setPending] = useState(false)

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

    setTitleError(null)
    setEstimateError(null)
    setFormError(null)
    setPending(true)

    const payload = {
      title: trimmedTitle,
      description: description.trim() === '' ? null : description.trim(),
      status,
      priority,
      project_id: project === '' ? null : Number(project),
      due_date: dueDate === '' ? null : dueDate,
      estimated_minutes: estimateValue,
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
        <label htmlFor={projectId}>Project</label>
        <select
          id={projectId}
          value={project}
          onChange={(event) => setProject(event.target.value)}
        >
          <option value="">No project (standalone)</option>
          {projects.map((item) => (
            <option key={item.id} value={item.id}>
              {item.title}
            </option>
          ))}
        </select>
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
