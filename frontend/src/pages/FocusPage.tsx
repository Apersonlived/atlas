import { useCallback, useEffect, useId, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { ConfirmDialog } from '../components/ConfirmDialog'
import { EmptyState } from '../components/EmptyState'
import { ErrorBanner } from '../components/ErrorBanner'
import { LoadingRows } from '../components/LoadingRows'
import { Modal } from '../components/Modal'
import { PageHeader } from '../components/PageHeader'
import { useFocus } from '../focus/FocusContext'
import {
  INTERRUPTION_CATEGORIES,
  focusStatusLabel,
  formatSessionWhen,
  interruptionCategoryLabel,
} from '../focus/labels'
import {
  sessionElapsedSeconds,
  sessionOvertimeSeconds,
  sessionRemainingSeconds,
} from '../focus/timer'
import { useTickingNow } from '../focus/useTickingNow'
import { useApiData } from '../hooks/useApiData'
import { api, errorMessage } from '../services/api'
import type {
  FocusInterruptionCategory,
  FocusSession,
  Task,
} from '../types/models'
import {
  formatMinutes,
  formatSecondsAsMinutes,
  formatTimer,
} from '../utils/format'

const HISTORY_LIMIT = 8
const QUICK_MINUTES = [15, 25, 45, 60] as const

interface FocusPageData {
  tasks: Task[]
  sessions: FocusSession[]
}

function isFinished(session: FocusSession): boolean {
  return session.status === 'completed' || session.status === 'abandoned'
}

function StartFocusForm({
  tasks,
  onStarted,
}: {
  tasks: Task[]
  onStarted: () => void
}) {
  const focus = useFocus()
  const taskId = useId()
  const minutesId = useId()
  const [selectedTask, setSelectedTask] = useState('')
  const [minutes, setMinutes] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [pending, setPending] = useState(false)

  const openTasks = tasks.filter((task) => task.status !== 'Completed')

  if (openTasks.length === 0) {
    return (
      <EmptyState
        title="No open tasks to focus on yet. Add a task first."
        action={
          <Link className="btn btn--ghost" to="/tasks">
            Open tasks
          </Link>
        }
      />
    )
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (selectedTask === '') {
      setError('Choose a task to focus on.')
      return
    }

    let plannedMinutes: number | null = null
    if (minutes.trim() !== '') {
      const value = Number(minutes)
      if (!Number.isInteger(value) || value < 1 || value > 1440) {
        setError('Use a whole number of minutes between 1 and 1440.')
        return
      }
      plannedMinutes = value
    }

    setPending(true)
    setError(null)
    try {
      await focus.startSession({
        task_id: Number(selectedTask),
        planned_minutes: plannedMinutes,
      })
      setMinutes('')
      onStarted()
    } catch (cause) {
      setError(errorMessage(cause))
    } finally {
      setPending(false)
    }
  }

  return (
    <section className="focus-start" aria-label="Start a focus session">
      <div className="focus-start__intro">
        <h2>Start a focus session</h2>
        <p className="quiet">
          Choose one task. A planned duration is optional; the session keeps
          working until you finish it.
        </p>
      </div>
      <form className="form" onSubmit={handleSubmit} noValidate>
        <div className="field">
          <label htmlFor={taskId}>Task</label>
          <select
            id={taskId}
            value={selectedTask}
            onChange={(event) => setSelectedTask(event.target.value)}
          >
            <option value="">Choose a task…</option>
            {openTasks.map((task) => (
              <option key={task.id} value={task.id}>
                {task.title}
                {task.project_id === null ? ' (standalone)' : ''}
              </option>
            ))}
          </select>
        </div>

        <div className="field">
          <label htmlFor={minutesId}>Planned minutes (optional)</label>
          <input
            id={minutesId}
            type="number"
            min={1}
            max={1440}
            step={1}
            placeholder="No fixed length"
            value={minutes}
            onChange={(event) => setMinutes(event.target.value)}
          />
          <div className="focus-quick-minutes" aria-label="Quick durations">
            {QUICK_MINUTES.map((value) => (
              <button
                key={value}
                type="button"
                className={
                  minutes === String(value) ? 'chip chip--active' : 'chip'
                }
                aria-pressed={minutes === String(value)}
                onClick={() => setMinutes(String(value))}
              >
                {value}m
              </button>
            ))}
            {minutes !== '' ? (
              <button
                type="button"
                className="chip"
                onClick={() => setMinutes('')}
              >
                Clear
              </button>
            ) : null}
          </div>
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
            disabled={pending}
          >
            {pending ? 'Starting…' : 'Start focus'}
          </button>
        </div>
      </form>
    </section>
  )
}

function ActiveSessionPanel({
  session,
  onFinished,
}: {
  session: FocusSession
  onFinished: (session: FocusSession) => void
}) {
  const focus = useFocus()
  const now = useTickingNow(session.status === 'active')
  const categoryId = useId()
  const interruptionNoteId = useId()
  const closingNoteId = useId()

  const [actionPending, setActionPending] = useState(false)
  const [actionError, setActionError] = useState<string | null>(null)
  const [category, setCategory] =
    useState<FocusInterruptionCategory>('internal')
  const [interruptionNote, setInterruptionNote] = useState('')
  const [interruptionPending, setInterruptionPending] = useState(false)
  const [interruptionError, setInterruptionError] = useState<string | null>(
    null,
  )
  const [finishOpen, setFinishOpen] = useState(false)
  const [finishNote, setFinishNote] = useState('')
  const [finishError, setFinishError] = useState<string | null>(null)
  const [finishPending, setFinishPending] = useState(false)
  const [abandonOpen, setAbandonOpen] = useState(false)

  const elapsed = sessionElapsedSeconds(
    session,
    focus.baseElapsed,
    focus.syncedAt,
    now,
  )
  const remaining = sessionRemainingSeconds(session, elapsed)
  const overtime = sessionOvertimeSeconds(session, elapsed)
  const plannedSeconds =
    session.planned_minutes === null ? null : session.planned_minutes * 60
  const progress =
    plannedSeconds === null
      ? null
      : Math.min(100, Math.round((elapsed / plannedSeconds) * 100))
  const hasPlan = session.planned_minutes !== null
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

  async function togglePaused() {
    setActionPending(true)
    setActionError(null)
    try {
      if (session.status === 'paused') {
        await focus.resumeSession()
      } else {
        await focus.pauseSession()
      }
    } catch (cause) {
      setActionError(errorMessage(cause))
    } finally {
      setActionPending(false)
    }
  }

  async function handleInterruption(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setInterruptionPending(true)
    setInterruptionError(null)
    try {
      await focus.recordInterruption({
        category,
        note: interruptionNote.trim() === '' ? null : interruptionNote.trim(),
      })
      setInterruptionNote('')
      setCategory('internal')
    } catch (cause) {
      setInterruptionError(errorMessage(cause))
    } finally {
      setInterruptionPending(false)
    }
  }

  async function handleFinish(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setFinishPending(true)
    setFinishError(null)
    try {
      const finished = await focus.finishSession(finishNote)
      setFinishOpen(false)
      setFinishNote('')
      onFinished(finished)
    } catch (cause) {
      setFinishError(errorMessage(cause))
    } finally {
      setFinishPending(false)
    }
  }

  async function handleAbandon() {
    const abandoned = await focus.abandonSession()
    setAbandonOpen(false)
    onFinished(abandoned)
  }

  return (
    <section className="focus-panel" aria-label="Active focus session">
      <div className="focus-panel__head">
        <div>
          <p className="focus-panel__eyebrow">
            {session.status === 'paused' ? 'Paused session' : 'Now focusing'}
          </p>
          <h2 className="focus-panel__task">{session.task_title}</h2>
        </div>
        <span className={`focus-status focus-status--${session.status}`}>
          {focusStatusLabel(session.status)}
        </span>
      </div>

      <div className="focus-timer">
        <span
          className={
            inOvertime
              ? 'focus-timer__clock focus-timer__clock--overtime'
              : 'focus-timer__clock'
          }
          aria-label={clockLabel}
        >
          {clockDisplay}
        </span>
        <p className="focus-timer__meta">
          {session.planned_minutes === null
            ? 'Open-ended session · no planned limit'
            : remaining !== null && remaining > 0
              ? `${formatMinutes(session.planned_minutes)} planned · ${formatTimer(elapsed)} elapsed`
              : `${formatMinutes(session.planned_minutes)} planned · planned time reached · ${formatTimer(elapsed)} total`}
        </p>
        {progress !== null ? (
          <div
            className="focus-progress"
            role="progressbar"
            aria-label="Session progress"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={progress}
          >
            <span
              className="focus-progress__fill"
              style={{ width: `${progress}%` }}
            />
          </div>
        ) : null}
      </div>

      {actionError ? (
        <p className="form-error" role="alert">
          {actionError}
        </p>
      ) : null}

      <div className="focus-controls">
        <button
          type="button"
          className="btn btn--ghost"
          onClick={() => {
            void togglePaused()
          }}
          disabled={actionPending}
        >
          {actionPending
            ? 'Saving…'
            : session.status === 'paused'
              ? 'Resume session'
              : 'Pause session'}
        </button>
        <button
          type="button"
          className="btn btn--primary"
          onClick={() => {
            setFinishError(null)
            setFinishOpen(true)
          }}
        >
          Finish session
        </button>
        <button
          type="button"
          className="btn btn--danger-text"
          onClick={() => setAbandonOpen(true)}
        >
          Abandon
        </button>
      </div>

      <div className="focus-interruptions">
        <div className="focus-interruptions__head">
          <h3>Interruptions</h3>
          <span className="section__count">
            {session.interruptions.length} recorded
          </span>
        </div>
        <p className="quiet quiet--footnote">
          Log what pulled you away. Recording an interruption does not stop the
          timer.
        </p>

        <form
          className="interruption-form"
          onSubmit={handleInterruption}
          noValidate
        >
          <div className="field">
            <label htmlFor={categoryId}>Interruption type</label>
            <select
              id={categoryId}
              value={category}
              onChange={(event) =>
                setCategory(event.target.value as FocusInterruptionCategory)
              }
            >
              {INTERRUPTION_CATEGORIES.map((item) => (
                <option key={item.value} value={item.value}>
                  {item.label}
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor={interruptionNoteId}>Note (optional)</label>
            <input
              id={interruptionNoteId}
              value={interruptionNote}
              onChange={(event) => setInterruptionNote(event.target.value)}
              maxLength={1000}
              placeholder="What pulled you away?"
            />
          </div>
          <button
            type="submit"
            className="btn btn--ghost btn--small"
            disabled={interruptionPending}
          >
            {interruptionPending ? 'Logging…' : 'Log interruption'}
          </button>
        </form>

        {interruptionError ? (
          <p className="form-error" role="alert">
            {interruptionError}
          </p>
        ) : null}

        {session.interruptions.length > 0 ? (
          <ul className="interruption-list">
            {session.interruptions.map((item) => (
              <li className="interruption-row" key={item.id}>
                <span className="interruption-row__category">
                  {interruptionCategoryLabel(item.category)}
                </span>
                {item.note ? (
                  <span className="interruption-row__note">{item.note}</span>
                ) : null}
                <span className="interruption-row__time">
                  {new Intl.DateTimeFormat(undefined, {
                    hour: 'numeric',
                    minute: '2-digit',
                  }).format(new Date(item.created_at))}
                </span>
              </li>
            ))}
          </ul>
        ) : null}
      </div>

      <Modal
        open={finishOpen}
        title="Finish focus session"
        onClose={() => setFinishOpen(false)}
      >
        <form className="form" onSubmit={handleFinish} noValidate>
          <p className="quiet">
            Actual focus: {formatSecondsAsMinutes(elapsed)}
            {session.planned_minutes !== null
              ? ` of ${formatMinutes(session.planned_minutes)} planned`
              : ''}
            {overtime !== null && overtime > 0
              ? ` · +${formatSecondsAsMinutes(overtime)} extra`
              : ''}
            {' · '}
            {session.interruptions.length}{' '}
            {session.interruptions.length === 1
              ? 'interruption'
              : 'interruptions'}
          </p>
          <div className="field">
            <label htmlFor={closingNoteId}>Closing note (optional)</label>
            <textarea
              id={closingNoteId}
              rows={3}
              maxLength={2000}
              value={finishNote}
              onChange={(event) => setFinishNote(event.target.value)}
              placeholder="Where did you leave off?"
            />
          </div>
          {finishError ? (
            <p className="form-error" role="alert">
              {finishError}
            </p>
          ) : null}
          <div className="form-actions">
            <button
              type="button"
              className="btn btn--ghost"
              onClick={() => setFinishOpen(false)}
              disabled={finishPending}
            >
              Cancel
            </button>
            <button
              type="submit"
              className="btn btn--primary"
              disabled={finishPending}
            >
              {finishPending ? 'Finishing…' : 'Complete session'}
            </button>
          </div>
        </form>
      </Modal>

      <ConfirmDialog
        open={abandonOpen}
        title="Abandon focus session"
        message="This stops the timer and marks the session abandoned. The time you did focus stays in your history."
        confirmLabel="Abandon session"
        pendingLabel="Abandoning…"
        onCancel={() => setAbandonOpen(false)}
        onConfirm={handleAbandon}
      />
    </section>
  )
}

function SessionSummary({ session }: { session: FocusSession }) {
  const actualSeconds = session.actual_seconds ?? 0
  const overtime = sessionOvertimeSeconds(session, actualSeconds)

  return (
    <section
      className="session-summary"
      aria-label="Session summary"
      aria-live="polite"
    >
      <div className="session-summary__head">
        <div>
          <p className="focus-panel__eyebrow">
            {session.status === 'completed'
              ? 'Session complete'
              : 'Session ended'}
          </p>
          <h2 className="session-summary__task">{session.task_title}</h2>
        </div>
        <span className={`focus-status focus-status--${session.status}`}>
          {focusStatusLabel(session.status)}
        </span>
      </div>
      <dl className="session-summary__stats">
        <div>
          <dt>Planned</dt>
          <dd>
            {session.planned_minutes === null
              ? 'Open-ended'
              : formatMinutes(session.planned_minutes)}
          </dd>
        </div>
        <div>
          <dt>Actual focus</dt>
          <dd>{formatSecondsAsMinutes(actualSeconds)}</dd>
        </div>
        <div>
          <dt>Extra time</dt>
          <dd>
            {overtime === null
              ? '—'
              : overtime > 0
                ? `+${formatSecondsAsMinutes(overtime)}`
                : 'None'}
          </dd>
        </div>
        <div>
          <dt>Interruptions</dt>
          <dd>{session.interruptions.length}</dd>
        </div>
      </dl>
      {session.closing_note ? (
        <p className="session-summary__note">{session.closing_note}</p>
      ) : null}
      <div className="session-summary__actions">
        <Link className="btn btn--ghost btn--small" to="/reflect">
          Reflect on this session
        </Link>
      </div>
    </section>
  )
}

export function FocusPage() {
  const focus = useFocus()

  const load = useCallback(async (): Promise<FocusPageData> => {
    const [tasks, sessions] = await Promise.all([
      api.listTasks({ sort: 'created' }),
      api.listFocusSessions({ limit: 20 }),
    ])
    return {
      tasks,
      sessions: sessions.filter(isFinished).slice(0, HISTORY_LIMIT),
    }
  }, [])

  const { data, loading, error, reload } = useApiData(load)
  const [lastFinished, setLastFinished] = useState<FocusSession | null>(null)
  const active = focus.activeSession
  const activeId = active?.id ?? null
  const previousActiveId = useRef<number | null>(null)

  useEffect(() => {
    const previous = previousActiveId.current
    previousActiveId.current = activeId
    if (previous !== null && activeId === null) {
      reload()
    }
  }, [activeId, reload])

  function handleFinished(session: FocusSession) {
    setLastFinished(session)
  }

  return (
    <div className="page">
      <PageHeader title="Focus" />
      <p className="quiet">
        Pick one task and work on it. Pause when you need to, log what pulled
        you away, and finish when you stop.
      </p>

      {focus.error ? (
        <ErrorBanner
          message={focus.error}
          onRetry={() => {
            void focus.reloadActive()
          }}
        />
      ) : null}

      {focus.loadingActive && !active ? (
        <LoadingRows rows={2} />
      ) : active ? (
        <ActiveSessionPanel
          key={active.id}
          session={active}
          onFinished={handleFinished}
        />
      ) : error && !data ? null : loading && !data ? (
        <LoadingRows rows={2} />
      ) : (
        <StartFocusForm
          tasks={data?.tasks ?? []}
          onStarted={() => {
            setLastFinished(null)
          }}
        />
      )}

      {error ? (
        <ErrorBanner message={error} onRetry={reload} />
      ) : null}

      {lastFinished ? <SessionSummary session={lastFinished} /> : null}

      <section className="section">
        <div className="section__header">
          <h2>Recent sessions</h2>
        </div>
        {loading && !data ? (
          <LoadingRows rows={3} />
        ) : error && !data ? null : (data?.sessions.length ?? 0) === 0 ? (
          <EmptyState title="Finished focus sessions will appear here." />
        ) : (
          <div className="list">
            {(data?.sessions ?? []).map((session) => (
              <article className="focus-history-row" key={session.id}>
                <div className="focus-history-row__body">
                  <div className="focus-history-row__heading">
                    <h3 className="focus-history-row__title">
                      {session.task_title}
                    </h3>
                    <span
                      className={`focus-status focus-status--${session.status}`}
                    >
                      {focusStatusLabel(session.status)}
                    </span>
                  </div>
                  <p className="focus-history-row__meta">
                    {formatSessionWhen(session.started_at)}
                    {' · '}
                    Planned{' '}
                    {session.planned_minutes === null
                      ? 'open-ended'
                      : formatMinutes(session.planned_minutes)}
                    {' · '}
                    Actual {formatSecondsAsMinutes(session.actual_seconds ?? 0)}
                    {session.planned_minutes !== null &&
                    (sessionOvertimeSeconds(
                      session,
                      session.actual_seconds ?? 0,
                    ) ?? 0) > 0
                      ? ` (+${formatSecondsAsMinutes(
                          sessionOvertimeSeconds(
                            session,
                            session.actual_seconds ?? 0,
                          ) ?? 0,
                        )} extra)`
                      : ''}
                    {' · '}
                    {session.interruptions.length}{' '}
                    {session.interruptions.length === 1
                      ? 'interruption'
                      : 'interruptions'}
                    {session.task_id === null ? ' · Task deleted later' : ''}
                  </p>
                  {session.closing_note ? (
                    <p className="focus-history-row__note">
                      {session.closing_note}
                    </p>
                  ) : null}
                </div>
              </article>
            ))}
          </div>
        )}
      </section>
    </div>
  )
}
