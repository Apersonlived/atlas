import { useState } from 'react'
import { Link } from 'react-router-dom'
import { errorMessage } from '../services/api'
import { formatTimer } from '../utils/format'
import { useFocus } from '../focus/FocusContext'
import { useTickingNow } from '../focus/useTickingNow'
import {
  sessionElapsedSeconds,
  sessionOvertimeSeconds,
  sessionRemainingSeconds,
} from '../focus/timer'

export function FloatingTimer() {
  const focus = useFocus()
  const active = focus.activeSession
  const now = useTickingNow(active?.status === 'active')
  const [pending, setPending] = useState(false)
  const [error, setError] = useState<string | null>(null)

  if (!active) {
    return null
  }

  const elapsed = sessionElapsedSeconds(
    active,
    focus.baseElapsed,
    focus.syncedAt,
    now,
  )
  const remaining = sessionRemainingSeconds(active, elapsed)
  const overtime = sessionOvertimeSeconds(active, elapsed)

  let timeLabel: string
  if (remaining === null) {
    timeLabel = `${formatTimer(elapsed)} elapsed`
  } else if (remaining > 0) {
    timeLabel = `${formatTimer(remaining)} left`
  } else {
    timeLabel = `+${formatTimer(overtime ?? 0)} extra`
  }

  async function togglePaused() {
    setPending(true)
    setError(null)
    try {
      if (active?.status === 'paused') {
        await focus.resumeSession()
      } else {
        await focus.pauseSession()
      }
    } catch (cause) {
      setError(errorMessage(cause))
    } finally {
      setPending(false)
    }
  }

  return (
    <aside className="floating-timer" aria-label="Focus timer">
      <div className="floating-timer__info">
        <Link className="floating-timer__title" to="/focus">
          {active.task_title}
        </Link>
        <span className="floating-timer__meta">
          <span
            className={
              active.status === 'paused'
                ? 'floating-timer__dot floating-timer__dot--paused'
                : 'floating-timer__dot'
            }
            aria-hidden="true"
          />
          {active.status === 'paused' ? 'Paused' : 'Focusing'} ·{' '}
          <span className="floating-timer__time">{timeLabel}</span>
        </span>
      </div>
      <div className="floating-timer__actions">
        <button
          type="button"
          className="btn btn--primary btn--small"
          onClick={() => {
            void togglePaused()
          }}
          disabled={pending}
          aria-label={
            active.status === 'paused'
              ? 'Resume focus session'
              : 'Pause focus session'
          }
        >
          {pending ? '…' : active.status === 'paused' ? 'Resume' : 'Pause'}
        </button>
        {window.atlasDesktop ? (
          <button
            type="button"
            className="btn btn--ghost btn--small"
            onClick={() => window.atlasDesktop?.showOverlay()}
            aria-label="Show always-on-top focus timer"
          >
            Overlay
          </button>
        ) : null}
        <Link className="btn btn--ghost btn--small" to="/focus">
          Focus
        </Link>
      </div>
      {error ? (
        <p className="floating-timer__error" role="alert">
          {error}
        </p>
      ) : null}
    </aside>
  )
}
