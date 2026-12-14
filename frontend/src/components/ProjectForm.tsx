import { useId, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { PRIORITIES, PROJECT_STATUSES } from '../constants'
import { api, errorMessage } from '../services/api'
import type { Priority, Project, ProjectStatus } from '../types/models'

interface ProjectFormProps {
  project?: Project
  onSaved: (project: Project) => void
  onCancel: () => void
}

export function ProjectForm({ project, onSaved, onCancel }: ProjectFormProps) {
  const titleId = useId()
  const descriptionId = useId()
  const statusId = useId()
  const priorityId = useId()
  const startDateId = useId()
  const targetDateId = useId()
  const titleRef = useRef<HTMLInputElement>(null)

  const [title, setTitle] = useState(project?.title ?? '')
  const [description, setDescription] = useState(project?.description ?? '')
  const [status, setStatus] = useState<ProjectStatus>(
    project?.status ?? 'Planned',
  )
  const [priority, setPriority] = useState<Priority>(
    project?.priority ?? 'Medium',
  )
  const [startDate, setStartDate] = useState(project?.start_date ?? '')
  const [targetDate, setTargetDate] = useState(project?.target_date ?? '')
  const [titleError, setTitleError] = useState<string | null>(null)
  const [formError, setFormError] = useState<string | null>(null)
  const [pending, setPending] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const trimmedTitle = title.trim()
    if (!trimmedTitle) {
      setTitleError('Give the project a title.')
      titleRef.current?.focus()
      return
    }

    setTitleError(null)
    setFormError(null)
    setPending(true)

    const payload = {
      title: trimmedTitle,
      description: description.trim() === '' ? null : description.trim(),
      status,
      priority,
      start_date: startDate === '' ? null : startDate,
      target_date: targetDate === '' ? null : targetDate,
    }

    try {
      const saved = project
        ? await api.updateProject(project.id, payload)
        : await api.createProject(payload)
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

      <div className="field-row">
        <div className="field">
          <label htmlFor={statusId}>Status</label>
          <select
            id={statusId}
            value={status}
            onChange={(event) =>
              setStatus(event.target.value as ProjectStatus)
            }
          >
            {PROJECT_STATUSES.map((value) => (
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
          <label htmlFor={startDateId}>Start date</label>
          <input
            id={startDateId}
            type="date"
            value={startDate}
            onChange={(event) => setStartDate(event.target.value)}
          />
        </div>
        <div className="field">
          <label htmlFor={targetDateId}>Target date</label>
          <input
            id={targetDateId}
            type="date"
            value={targetDate}
            onChange={(event) => setTargetDate(event.target.value)}
          />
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
          {pending ? 'Saving…' : project ? 'Save changes' : 'Create project'}
        </button>
      </div>
    </form>
  )
}
