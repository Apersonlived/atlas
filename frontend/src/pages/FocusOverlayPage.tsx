import { useEffect, useRef, useState } from 'react'
import { useFocus } from '../focus/FocusContext'
import {
  sessionElapsedSeconds,
  sessionOvertimeSeconds,
  sessionRemainingSeconds,
} from '../focus/timer'
import { useTickingNow } from '../focus/useTickingNow'
import { errorMessage } from '../services/api'
import { formatTimer } from '../utils/format'

function openMainWindow() {
  if (window.atlasDesktop) {
    window.atlasDesktop.openMain()
  } else {
    window.location.assign('/focus')
  }
}

function hideOverlayWindow() {
  window.atlasDesktop?.hideOverlay()
}

export function FocusOverlayPage() {
  const focus = useFocus()
  const active = focus.activeSession
  const now = useTickingNow(active?.status === 'active')
  const [pending, setPending] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [confirmFinish, setConfirmFinish] = useState(false)
  const wasActive = useRef(false)

  useEffect(() => {
    document.documentElement.classList.add('focus-overlay-active')
    document.body.classList.add('focus-overlay-active')
    return () => {
      document.documentElement.classList.remove('focus-overlay-active')
      document.body.classList.remove('focus-overlay-active')
    }
  }, [])

  useEffect(() => {
    if (active) {
      if (!wasActive.current) {
        setConfirmFinish(false)
        setError(null)
        window.atlasDesktop?.showOverlay()
      }
      wasActive.current = true
      return
    }
    if (wasActive.current) {
      wasActive.current = false
      setConfirmFinish(false)
      window.atlasDesktop?.hideOverlay()
    }
  }, [active])

  const elapsed = active
    ? sessionElapsedSeconds(active, focus.baseElapsed, focus.syncedAt, now)
    : 0
  const remaining = active ? sessionRemainingSeconds(active, elapsed) : null
  const overtime = active ? sessionOvertimeSeconds(active, elapsed) : null
  const hasPlan = active?.planned_minutes !== null && active !== null
  const inOvertime = hasPlan && remaining === 0
  const clockSeconds = hasPlan
    ? inOvertime
      ? overtime ?? 0
      : remaining ?? 0
    : elapsed
  const clockDisplay = inOvertime
    ? `+${formatTimer(clockSeconds)}`
    : formatTimer(clockSeconds)
  const clockLabel = inOvertime
    ? `Extra time ${formatTimer(clockSeconds)}`
    : hasPlan
      ? `Time remaining ${formatTimer(clockSeconds)}`
      : `Elapsed time ${formatTimer(elapsed)}`
  const statusLabel = !active
    ? ''
    : active.status === 'paused'
      ? 'Paused'
      : inOvertime
        ? 'Extra time'
        : hasPlan
          ? 'Focusing'
          : 'Open-ended'

  async function togglePaused() {
    if (!active) {
      return
    }
    setPending(true)
    setError(null)
    try {
      if (active.status === 'paused') {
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

  async function finishNow() {
    if (!active) {
      return
    }
    setPending(true)
    setError(null)
    try {
      await focus.finishSession()
      setConfirmFinish(false)
    } catch (cause) {
      setError(errorMessage(cause))
    } finally {
      setPending(false)
    }
  }

  return (
    <div className="focus-overlay-page">
      <section
        className={
          active ? 'focus-overlay' : 'focus-overlay focus-overlay--idle'
        }
        aria-label="Desktop focus timer"
      >
        <header className="focus-overlay__bar">
          <span className="focus-overlay__brand">ATLAS · Focus</span>
          <div className="focus-overlay__bar-actions">
            <button
              type="button"
              className="focus-overlay__text-button"
              onClick={openMainWindow}
            >
              Open app
            </button>
            <button
              type="button"
              className="focus-overlay__icon-button"
              onClick={hideOverlayWindow}
              aria-label="Hide focus timer"
            >
              ×
            </button>
          </div>
        </header>

        {active ? (
          <>
            <div className="focus-overlay__title" title={active.task_title}>
              {active.task_title}
            </div>
            <div className="focus-overlay__timer">
              <span
                className={
                  inOvertime
                    ? 'focus-overlay__clock focus-overlay__clock--overtime'
                    : 'focus-overlay__clock'
                }
                aria-label={clockLabel}
              >
                {clockDisplay}
              </span>
              <span className="focus-overlay__status">{statusLabel}</span>
            </div>

            {error ? (
              <p className="focus-overlay__error" role="alert">
                {error}
              </p>
            ) : null}

            {confirmFinish ? (
              <div className="focus-overlay__controls">
                <span className="focus-overlay__confirm">Finish session?</span>
                <button
                  type="button"
                  className="btn btn--ghost btn--small"
                  onClick={() => setConfirmFinish(false)}
                  disabled={pending}
                >
                  Keep going
                </button>
                <button
                  type="button"
                  className="btn btn--primary btn--small"
                  onClick={() => {
                    void finishNow()
                  }}
                  disabled={pending}
                >
                  {pending ? 'Saving…' : 'Finish'}
                </button>
              </div>
            ) : (
              <div className="focus-overlay__controls">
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
                  {pending
                    ? 'Saving…'
                    : active.status === 'paused'
                      ? 'Resume'
                      : 'Pause'}
                </button>
                <button
                  type="button"
                  className="btn btn--ghost btn--small"
                  onClick={() => setConfirmFinish(true)}
                  disabled={pending}
                >
                  Finish
                </button>
              </div>
            )}
          </>
        ) : (
          <div className="focus-overlay__idle">
            <span>No active focus session.</span>
            <button
              type="button"
              className="btn btn--ghost btn--small"
              onClick={openMainWindow}
            >
              Start one in ATLAS
            </button>
          </div>
        )}
      </section>
    </div>
  )
}
