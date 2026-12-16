import { useState } from 'react'
import type { FormEvent } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/useAuth'
import { AuthCard } from '../components/AuthCard'
import { errorMessage } from '../services/api'

const MIN_PASSWORD_LENGTH = 12

export function RegisterPage() {
  const { account, loading, register } = useAuth()
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [inviteCode, setInviteCode] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [pending, setPending] = useState(false)

  if (!loading && account) {
    return <Navigate to="/" replace />
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (password.length < MIN_PASSWORD_LENGTH) {
      setError(`Password must be at least ${MIN_PASSWORD_LENGTH} characters.`)
      return
    }
    setError(null)
    setPending(true)
    try {
      await register(
        email.trim(),
        password,
        inviteCode.trim() || undefined,
      )
      navigate('/', { replace: true })
    } catch (cause) {
      setError(errorMessage(cause))
    } finally {
      setPending(false)
    }
  }

  return (
    <AuthCard eyebrow="A fresh start" title="Make a quiet space for your work.">
      <form className="form" onSubmit={handleSubmit} noValidate>
        <div className="field">
          <label htmlFor="register-email">Email</label>
          <input
            id="register-email"
            name="email"
            type="email"
            autoComplete="email"
            required
            value={email}
            onChange={(event) => setEmail(event.target.value)}
          />
        </div>
        <div className="field">
          <label htmlFor="register-password">Password</label>
          <input
            id="register-password"
            name="password"
            type="password"
            autoComplete="new-password"
            required
            minLength={MIN_PASSWORD_LENGTH}
            value={password}
            onChange={(event) => setPassword(event.target.value)}
          />
          <p className="field__hint">
            At least {MIN_PASSWORD_LENGTH} characters. A short phrase works well.
          </p>
        </div>
        <div className="field">
          <label htmlFor="register-invite">Invite code (optional)</label>
          <input
            id="register-invite"
            name="invite_code"
            type="text"
            autoComplete="off"
            value={inviteCode}
            onChange={(event) => setInviteCode(event.target.value)}
          />
          <p className="field__hint">
            Only needed if this instance asks for one.
          </p>
        </div>
        {error ? (
          <p className="form-error" role="alert">
            {error}
          </p>
        ) : null}
        <div className="form-actions">
          <button
            type="submit"
            className="btn btn--primary"
            disabled={pending || !email.trim() || !password}
          >
            {pending ? 'Creating account…' : 'Create account'}
          </button>
        </div>
      </form>
      <p className="auth-card__footer">
        Already have an account?{' '}
        <Link className="text-link" to="/login">
          Sign in
        </Link>
      </p>
    </AuthCard>
  )
}
