import { useCallback, useId, useState } from 'react'
import type { FormEvent } from 'react'
import { ConfirmDialog } from '../components/ConfirmDialog'
import { ErrorBanner } from '../components/ErrorBanner'
import { LoadingRows } from '../components/LoadingRows'
import { PageHeader } from '../components/PageHeader'
import { StatusPill } from '../components/StatusPill'
import { useApiData } from '../hooks/useApiData'
import { api, ApiError, errorMessage } from '../services/api'
import type {
  Plan,
  Reflection,
  ReflectionInput,
  WeeklySummary,
} from '../types/models'
import {
  addDays,
  formatMinuteCount,
  formatMinutes,
  formatShortDate,
  localDateString,
  parseDateOnly,
  startOfWeek,
} from '../utils/format'

function formatReflectionDate(value: string): string {
  return new Intl.DateTimeFormat(undefined, {
    weekday: 'long',
    month: 'long',
    day: 'numeric',
    year: 'numeric',
  }).format(parseDateOnly(value))
}

interface DailyData {
  reflection: Reflection | null
  plan: Plan | null
}

function isMissing(cause: unknown): boolean {
  return cause instanceof ApiError && cause.status === 404
}

function ReflectionForm({
  date,
  reflection,
  onSaved,
  onDeleted,
}: {
  date: string
  reflection: Reflection | null
  onSaved: () => void
  onDeleted: () => void
}) {
  const completedId = useId()
  const blockersId = useId()
  const distractionsId = useId()
  const notesId = useId()

  const [completedWork, setCompletedWork] = useState(
    reflection?.completed_work ?? '',
  )
  const [blockers, setBlockers] = useState(reflection?.blockers ?? '')
  const [distractions, setDistractions] = useState(
    reflection?.distractions ?? '',
  )
  const [notes, setNotes] = useState(reflection?.notes ?? '')
  const [error, setError] = useState<string | null>(null)
  const [pending, setPending] = useState(false)
  const [deleteOpen, setDeleteOpen] = useState(false)

  function clean(value: string): string | null {
    const trimmed = value.trim()
    return trimmed === '' ? null : trimmed
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const payload: ReflectionInput = {
      completed_work: clean(completedWork),
      blockers: clean(blockers),
      distractions: clean(distractions),
      notes: clean(notes),
    }
    if (
      payload.completed_work === null &&
      payload.blockers === null &&
      payload.distractions === null &&
      payload.notes === null
    ) {
      setError('Add at least one reflection note before saving.')
      return
    }

    setPending(true)
    setError(null)
    try {
      await api.saveReflection(date, payload)
      onSaved()
    } catch (cause) {
      setError(errorMessage(cause))
    } finally {
      setPending(false)
    }
  }

  async function handleDelete() {
    await api.deleteReflection(date)
    setDeleteOpen(false)
    onDeleted()
  }

  return (
    <>
      <form className="form reflect-form" onSubmit={handleSubmit} noValidate>
        <div className="field">
          <label htmlFor={completedId}>Completed work</label>
          <textarea
            id={completedId}
            rows={3}
            maxLength={5000}
            value={completedWork}
            onChange={(event) => setCompletedWork(event.target.value)}
            placeholder="What did you finish today?"
          />
        </div>
        <div className="field">
          <label htmlFor={blockersId}>Blockers</label>
          <textarea
            id={blockersId}
            rows={2}
            maxLength={5000}
            value={blockers}
            onChange={(event) => setBlockers(event.target.value)}
            placeholder="What slowed you down? Put each blocker on its own line."
          />
        </div>
        <div className="field">
          <label htmlFor={distractionsId}>Distractions</label>
          <textarea
            id={distractionsId}
            rows={2}
            maxLength={5000}
            value={distractions}
            onChange={(event) => setDistractions(event.target.value)}
            placeholder="What pulled your attention away? One per line."
          />
        </div>
        <div className="field">
          <label htmlFor={notesId}>Notes (optional)</label>
          <textarea
            id={notesId}
            rows={2}
            maxLength={5000}
            value={notes}
            onChange={(event) => setNotes(event.target.value)}
            placeholder="Anything else worth remembering."
          />
        </div>

        {error ? (
          <p className="form-error" role="alert">
            {error}
          </p>
        ) : null}

        <div className="reflect-form__actions">
          <button
            type="submit"
            className="btn btn--primary"
            disabled={pending}
          >
            {pending
              ? 'Saving…'
              : reflection
                ? 'Update reflection'
                : 'Save reflection'}
          </button>
          {reflection ? (
            <button
              type="button"
              className="btn btn--danger-text btn--small"
              onClick={() => setDeleteOpen(true)}
              disabled={pending}
            >
              Delete reflection
            </button>
          ) : null}
        </div>
      </form>

      <ConfirmDialog
        open={deleteOpen}
        title="Delete reflection"
        message={`Delete the reflection for ${formatReflectionDate(date)}? This cannot be undone.`}
        confirmLabel="Delete reflection"
        pendingLabel="Deleting…"
        onCancel={() => setDeleteOpen(false)}
        onConfirm={handleDelete}
      />
    </>
  )
}

function DailyReflectionBody({ date }: { date: string }) {
  const load = useCallback(async (): Promise<DailyData> => {
    const [reflection, plan] = await Promise.all([
      api.getReflection(date).catch((cause: unknown) => {
        if (isMissing(cause)) {
          return null
        }
        throw cause
      }),
      api.getPlan(date).catch((cause: unknown) => {
        if (isMissing(cause)) {
          return null
        }
        throw cause
      }),
    ])
    return { reflection, plan }
  }, [date])

  const { data, loading, error, reload } = useApiData(load)
  const [notice, setNotice] = useState<string | null>(null)
  const today = localDateString()

  if (loading && !data) {
    return <LoadingRows rows={4} />
  }

  if (error && !data) {
    return <ErrorBanner message={error} onRetry={reload} />
  }

  if (!data) {
    return null
  }

  const { reflection, plan } = data
  const unfinished =
    plan && !plan.is_rest_day
      ? plan.items.filter((item) => item.task_status !== 'Completed')
      : []

  return (
    <>
      <header className="reflect-day-head">
        <p className="today-header__date">{date === today ? 'Today' : 'Day'}</p>
        <h2 className="reflect-day-title">{formatReflectionDate(date)}</h2>
      </header>

      {notice ? (
        <p className="notice" role="status">
          {notice}
        </p>
      ) : null}
      {error ? <ErrorBanner message={error} onRetry={reload} /> : null}

      <section className="reflect-card" aria-label="Daily reflection form">
        <h3 className="reflect-card__heading">Daily reflection</h3>
        <p className="quiet">
          A short, honest look at the day. Leave out anything you do not need.
        </p>
        <ReflectionForm
          key={`${date}:${reflection?.updated_at ?? 'new'}`}
          date={date}
          reflection={reflection}
          onSaved={() => {
            setNotice('Reflection saved.')
            reload()
          }}
          onDeleted={() => {
            setNotice('Reflection deleted.')
            reload()
          }}
        />
      </section>

      <section className="reflect-card" aria-label="Unfinished tasks">
        <h3 className="reflect-card__heading">Unfinished tasks</h3>
        {plan === null ? (
          <p className="quiet">No plan was made for this day.</p>
        ) : plan.is_rest_day ? (
          <p className="quiet">This was a rest day.</p>
        ) : unfinished.length === 0 ? (
          <p className="quiet">Every planned task for this day is done.</p>
        ) : (
          <div className="list">
            {unfinished.map((item) => (
              <div className="history-row" key={item.id}>
                <span className="history-row__body">
                  <span className="history-row__title">{item.task_title}</span>
                  <span className="history-row__meta">
                    {item.project_title ?? 'No project'}
                    {item.planned_minutes !== null
                      ? ` · ${formatMinutes(item.planned_minutes)} planned`
                      : ''}
                    {` · ${item.task_status ?? 'Task deleted later'}`}
                  </span>
                </span>
                {item.task_status ? (
                  <StatusPill status={item.task_status} />
                ) : null}
              </div>
            ))}
          </div>
        )}
        <p className="quiet quiet--footnote">
          Unfinished tasks are read from that day’s plan. They are not stored
          again in the reflection.
        </p>
      </section>
    </>
  )
}

function DailyReflectionPanel() {
  const today = localDateString()
  const [date, setDate] = useState(today)

  return (
    <section className="reflect-daily" aria-label="Daily reflection">
      <div className="reflect-day-bar">
        <button
          type="button"
          className="btn btn--ghost btn--small"
          onClick={() => setDate(addDays(date, -1))}
        >
          Previous day
        </button>
        <div className="field reflect-day-picker">
          <label htmlFor="reflection-day">Day</label>
          <input
            id="reflection-day"
            type="date"
            value={date}
            max={today}
            onChange={(event) => {
              const value = event.target.value
              if (value !== '' && value <= today) {
                setDate(value)
              }
            }}
          />
        </div>
        <button
          type="button"
          className="btn btn--ghost btn--small"
          onClick={() => setDate(addDays(date, 1))}
          disabled={date >= today}
        >
          Next day
        </button>
        {date !== today ? (
          <button
            type="button"
            className="btn btn--ghost btn--small"
            onClick={() => setDate(today)}
          >
            Today
          </button>
        ) : null}
      </div>

      <DailyReflectionBody key={date} date={date} />
    </section>
  )
}

interface WeeklySummaryData {
  summary: WeeklySummary
}

function WeeklySummaryBody({ weekStart }: { weekStart: string }) {
  const load = useCallback(async (): Promise<WeeklySummaryData> => {
    const summary = await api.getWeeklySummary(weekStart)
    return { summary }
  }, [weekStart])

  const { data, loading, error, reload } = useApiData(load)

  if (loading && !data) {
    return <LoadingRows rows={5} />
  }
  if (error && !data) {
    return <ErrorBanner message={error} onRetry={reload} />
  }
  if (!data) {
    return null
  }

  const summary = data.summary
  const { focus, tasks, recurring_obstacles: recurring } = summary
  const breakdown = focus.interruptions_by_category

  return (
    <>
      {error ? <ErrorBanner message={error} onRetry={reload} /> : null}

      <section className="stats" aria-label="Weekly focus summary">
        <div className="stat-card">
          <span className="stat-card__value">
            {focus.actual_minutes}
            <span className="stat-card__unit"> min</span>
          </span>
          <span className="stat-card__label">Actual focus time</span>
          <span className="stat-card__note">
            {focus.planned_minutes} min planned across{' '}
            {focus.completed_sessions} completed{' '}
            {focus.completed_sessions === 1 ? 'session' : 'sessions'}
          </span>
        </div>
        <div className="stat-card">
          <span className="stat-card__value">{focus.interruptions_total}</span>
          <span className="stat-card__label">Interruptions logged</span>
          <span className="stat-card__note">
            {breakdown.internal} internal · {breakdown.external} external ·{' '}
            {breakdown.break} break · {breakdown.other} other
          </span>
        </div>
        <div className="stat-card">
          <span className="stat-card__value">{tasks.tasks_completed}</span>
          <span className="stat-card__label">Tasks completed</span>
          <span className="stat-card__note">
            {tasks.mits_kept} of {tasks.mits_planned} most important tasks kept
          </span>
        </div>
        <div className="stat-card">
          <span className="stat-card__value">{summary.reflections_count}</span>
          <span className="stat-card__label">Daily reflections</span>
          <span className="stat-card__note">
            {tasks.days_planned} planned {tasks.days_planned === 1 ? 'day' : 'days'}
            {tasks.rest_days > 0
              ? ` · ${tasks.rest_days} rest ${tasks.rest_days === 1 ? 'day' : 'days'}`
              : ''}
          </span>
        </div>
      </section>

      <section className="section" aria-label="Weekly insights">
        <div className="section__header">
          <h2>What the week shows</h2>
        </div>
        <ul className="insight-list">
          {summary.insights.map((insight) => (
            <li key={insight}>{insight}</li>
          ))}
        </ul>
      </section>

      <div className="weekly-grid">
        <section className="reflect-card" aria-label="Week totals">
          <h3 className="reflect-card__heading">Week totals</h3>
          <dl className="weekly-facts">
            <div>
              <dt>Completed sessions</dt>
              <dd>{focus.completed_sessions}</dd>
            </div>
            <div>
              <dt>Abandoned sessions</dt>
              <dd>{focus.abandoned_sessions}</dd>
            </div>
            <div>
              <dt>Planned focus</dt>
              <dd>{formatMinuteCount(focus.planned_minutes)}</dd>
            </div>
            <div>
              <dt>Actual focus</dt>
              <dd>{formatMinuteCount(focus.actual_minutes)}</dd>
            </div>
            <div>
              <dt>Planned tasks</dt>
              <dd>{tasks.planned_items}</dd>
            </div>
            <div>
              <dt>Left unfinished</dt>
              <dd>{tasks.unfinished_items}</dd>
            </div>
          </dl>
          <div className="category-counts" aria-label="Interruptions by category">
            <span className="category-counts__item">
              Internal {breakdown.internal}
            </span>
            <span className="category-counts__item">
              External {breakdown.external}
            </span>
            <span className="category-counts__item">
              Breaks {breakdown.break}
            </span>
            <span className="category-counts__item">
              Other {breakdown.other}
            </span>
          </div>
        </section>

        <section className="reflect-card" aria-label="Recurring obstacles">
          <h3 className="reflect-card__heading">Recurring obstacles</h3>
          <p className="quiet quiet--footnote">
            Lines that appeared on more than one reflection day this week.
          </p>
          <div className="obstacle-groups">
            <div>
              <h4 className="obstacle-groups__label">Blockers</h4>
              {recurring.blockers.length === 0 ? (
                <p className="quiet">No recurring blockers.</p>
              ) : (
                <ul className="obstacle-list">
                  {recurring.blockers.map((item) => (
                    <li key={item.text}>
                      <span>{item.text}</span>
                      <span className="obstacle-list__count">
                        {item.count} days
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
            <div>
              <h4 className="obstacle-groups__label">Distractions</h4>
              {recurring.distractions.length === 0 ? (
                <p className="quiet">No recurring distractions.</p>
              ) : (
                <ul className="obstacle-list">
                  {recurring.distractions.map((item) => (
                    <li key={item.text}>
                      <span>{item.text}</span>
                      <span className="obstacle-list__count">
                        {item.count} days
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        </section>
      </div>

      <section className="section" aria-label="Focus time by task">
        <div className="section__header">
          <h2>Focus time by task</h2>
        </div>
        {summary.task_time.length === 0 ? (
          <p className="quiet">
            Complete a focus session during this week to see time by task.
          </p>
        ) : (
          <div className="list">
            {summary.task_time.map((item) => (
              <div
                className="task-time-row"
                key={`${item.task_id ?? 'deleted'}:${item.task_title}`}
              >
                <div className="task-time-row__body">
                  <span className="task-time-row__title">
                    {item.task_title}
                  </span>
                  <span className="task-time-row__meta">
                    {item.session_count}{' '}
                    {item.session_count === 1 ? 'session' : 'sessions'} ·{' '}
                    {formatMinuteCount(item.planned_minutes)} planned ·{' '}
                    {item.interruption_count}{' '}
                    {item.interruption_count === 1
                      ? 'interruption'
                      : 'interruptions'}
                  </span>
                </div>
                <span className="task-time-row__minutes">
                  {formatMinuteCount(item.actual_minutes)}
                </span>
              </div>
            ))}
          </div>
        )}
      </section>
    </>
  )
}

function WeeklyReviewPanel() {
  const today = localDateString()
  const loadPreferences = useCallback(async () => {
    try {
      return await api.getCommitmentSettings()
    } catch {
      return null
    }
  }, [])
  const preferences = useApiData(loadPreferences)
  const weekStartDay = preferences.data?.week_start ?? 0
  const thisWeek = startOfWeek(today, weekStartDay)
  const [weekStart, setWeekStart] = useState<string | null>(null)
  const activeWeek = weekStart ?? thisWeek

  return (
    <section className="weekly" aria-label="Weekly review">
      <div className="weekly__nav">
        <button
          type="button"
          className="btn btn--ghost btn--small"
          onClick={() => setWeekStart(addDays(activeWeek, -7))}
        >
          Previous week
        </button>
        <div className="weekly__range">
          <span className="weekly__label">
            {activeWeek === thisWeek ? 'This week' : 'Week of'}
          </span>
          <span className="weekly__dates">
            {formatShortDate(activeWeek)} — {formatShortDate(addDays(activeWeek, 6))}
          </span>
        </div>
        <button
          type="button"
          className="btn btn--ghost btn--small"
          onClick={() => setWeekStart(addDays(activeWeek, 7))}
          disabled={activeWeek >= thisWeek}
        >
          Next week
        </button>
      </div>

      <WeeklySummaryBody key={activeWeek} weekStart={activeWeek} />
    </section>
  )
}

export function ReflectPage() {
  const [view, setView] = useState<'daily' | 'weekly'>('daily')

  return (
    <div className="page">
      <PageHeader title="Reflect" />
      <p className="quiet">
        Look back at what you did and what got in the way. Notes stay private
        to this account.
      </p>

      <div
        className="view-switch reflect-switch"
        role="group"
        aria-label="Reflect view"
      >
        <button
          type="button"
          className={
            view === 'daily'
              ? 'view-switch__item view-switch__item--active'
              : 'view-switch__item'
          }
          aria-pressed={view === 'daily'}
          onClick={() => setView('daily')}
        >
          Daily reflection
        </button>
        <button
          type="button"
          className={
            view === 'weekly'
              ? 'view-switch__item view-switch__item--active'
              : 'view-switch__item'
          }
          aria-pressed={view === 'weekly'}
          onClick={() => setView('weekly')}
        >
          Weekly review
        </button>
      </div>

      {view === 'daily' ? <DailyReflectionPanel /> : <WeeklyReviewPanel />}
    </div>
  )
}
