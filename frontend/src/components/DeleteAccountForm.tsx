import { useId, useState } from 'react'
import type { FormEvent } from 'react'
import { api, errorMessage } from '../services/api'

interface DeleteAccountFormProps {
  email: string
  onCancel: () => void
  onDeleted: () => void
}

export function DeleteAccountForm({
  email,
  onCancel,
  onDeleted,
}: DeleteAccountFormProps) {
  const emailId = useId()
  const passwordId = useId()
  const [confirmEmail, setConfirmEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [pending, setPending] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError(null)

    if (confirmEmail.trim().toLowerCase() !== email.toLowerCase()) {
      setError(`Type ${email} to confirm.`)
      return
    }
    if (!password) {
      setError('Enter your password to confirm.')
      return
    }

    setPending(true)
    try {
      await api.deleteAccount({
        email: confirmEmail.trim(),
        password,
      })
      onDeleted()
    } catch (cause) {
      setError(errorMessage(cause))
      setPending(false)
    }
  }

  return (
    <form className="form" onSubmit={handleSubmit} noValidate>
      <p className="confirm__text">
        This permanently deletes <strong>{email}</strong> and every project,
        task, idea, plan, and setting it owns. This cannot be undone.
      </p>

      <div className="field">
        <label htmlFor={emailId}>Type your email to confirm</label>
        <input
          id={emailId}
          value={confirmEmail}
          onChange={(event) => setConfirmEmail(event.target.value)}
          autoComplete="off"
          spellCheck={false}
          required
        />
      </div>

      <div className="field">
        <label htmlFor={passwordId}>Password</label>
        <input
          id={passwordId}
          type="password"
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          autoComplete="current-password"
          required
        />
      </div>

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
        <button type="submit" className="btn btn--danger" disabled={pending}>
          {pending ? 'Deleting account…' : 'Delete account permanently'}
        </button>
      </div>
    </form>
  )
}
