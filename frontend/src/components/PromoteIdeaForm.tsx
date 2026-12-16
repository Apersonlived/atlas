import { useId, useState } from 'react'
import type { FormEvent } from 'react'
import { PRIORITIES, PROJECT_STATUSES } from '../constants'
import { api, errorMessage } from '../services/api'
import type { Idea, Priority, ProjectStatus } from '../types/models'

interface PromoteIdeaFormProps {
  idea: Idea
  onPromoted: (idea: Idea) => void
  onCancel: () => void
}

export function PromoteIdeaForm({
  idea,
  onPromoted,
  onCancel,
}: PromoteIdeaFormProps) {
  const statusId = useId()
  const priorityId = useId()
  const [status, setStatus] = useState<ProjectStatus>('Planned')
  const [priority, setPriority] = useState<Priority>('Medium')
  const [error, setError] = useState<string | null>(null)
  const [pending, setPending] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError(null)
    setPending(true)
    try {
      const promoted = await api.promoteIdea(idea.id, { status, priority })
      onPromoted(promoted)
    } catch (cause) {
      setError(errorMessage(cause))
      setPending(false)
    }
  }

  return (
    <form className="form" onSubmit={handleSubmit} noValidate>
      <p className="confirm__text">
        This creates a project named <strong>{idea.title}</strong>
        {idea.note ? ' with the note as its description' : ''}.
      </p>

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

      <p className="field__hint">
        Planned keeps your active-project limit clear. You can start it
        whenever you are ready.
      </p>

      {error ? (
        <p className="form-error" role="alert">
          {error}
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
          {pending ? 'Creating project…' : 'Create project'}
        </button>
      </div>
    </form>
  )
}
