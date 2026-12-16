import { useId, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { api, errorMessage } from '../services/api'

export function IdeaCaptureForm({ onCaptured }: { onCaptured: () => void }) {
  const titleId = useId()
  const noteId = useId()
  const titleRef = useRef<HTMLInputElement>(null)
  const [title, setTitle] = useState('')
  const [note, setNote] = useState('')
  const [titleError, setTitleError] = useState<string | null>(null)
  const [formError, setFormError] = useState<string | null>(null)
  const [pending, setPending] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const trimmedTitle = title.trim()
    if (!trimmedTitle) {
      setTitleError('Give the idea a short title.')
      titleRef.current?.focus()
      return
    }

    setTitleError(null)
    setFormError(null)
    setPending(true)

    try {
      await api.createIdea({
        title: trimmedTitle,
        note: note.trim() === '' ? null : note.trim(),
      })
      setTitle('')
      setNote('')
      onCaptured()
      titleRef.current?.focus()
    } catch (cause) {
      setFormError(errorMessage(cause))
    } finally {
      setPending(false)
    }
  }

  return (
    <section className="idea-capture" aria-label="Capture an idea">
      <div className="idea-capture__intro">
        <h2>Park a new idea</h2>
        <p className="quiet">
          Capture it now so it does not pull you away from current work.
        </p>
      </div>
      <form className="form" onSubmit={handleSubmit} noValidate>
        <div className="field">
          <label htmlFor={titleId}>Idea</label>
          <input
            id={titleId}
            ref={titleRef}
            value={title}
            onChange={(event) => setTitle(event.target.value)}
            maxLength={200}
            placeholder="Something you want to explore later"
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
          <label htmlFor={noteId}>Note (optional)</label>
          <textarea
            id={noteId}
            value={note}
            onChange={(event) => setNote(event.target.value)}
            maxLength={5000}
            rows={2}
            placeholder="A little context, if it helps"
          />
        </div>

        {formError ? (
          <p className="form-error" role="alert">
            {formError}
          </p>
        ) : null}

        <div className="form-actions">
          <button type="submit" className="btn btn--primary" disabled={pending}>
            {pending ? 'Parking…' : 'Capture idea'}
          </button>
        </div>
      </form>
    </section>
  )
}
