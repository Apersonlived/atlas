import { useCallback, useState } from 'react'
import type { FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { EmptyState } from '../components/EmptyState'
import { ErrorBanner } from '../components/ErrorBanner'
import { LoadingRows } from '../components/LoadingRows'
import { MomentumStrip } from '../components/MomentumStrip'
import { OutcomeBadge } from '../components/OutcomeBadge'
import { ViewSwitch } from '../components/ViewSwitch'
import { useApiData } from '../hooks/useApiData'
import { api, errorMessage } from '../services/api'
import type {
  CommitmentSettings,
  Overview,
  PlanSummary,
  ProjectGuard,
} from '../types/models'
import {
  formatMinuteCount,
  formatMinutes,
  formatShortDate,
} from '../utils/format'

const PERIODS = [7, 30, 90] as const
type Period = (typeof PERIODS)[number]

interface OverviewData {
  overview: Overview
  guard: ProjectGuard
  settings: CommitmentSettings
}

interface LimitsFormProps {
  settings: CommitmentSettings
  pending: boolean
  onSave: (limit: number, minutes: number) => Promise<void>
}

function LimitsForm({ settings, pending, onSave }: LimitsFormProps) {
  const [activeLimit, setActiveLimit] = useState(() =>
    String(settings.active_project_limit),
  )
  const [capacity, setCapacity] = useState(() =>
    String(settings.daily_capacity_minutes),
  )
  const [error, setError] = useState<string | null>(null)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const limit = Number(activeLimit)
    const minutes = Number(capacity)
    if (!Number.isInteger(limit) || limit < 1 || limit > 50) {
      setError('Active project limit must be between 1 and 50.')
      return
    }
    if (!Number.isInteger(minutes) || minutes < 1 || minutes > 1440) {
      setError('Daily capacity must be between 1 and 1440 minutes.')
      return
    }

    setError(null)
    try {
      await onSave(limit, minutes)
    } catch (cause) {
      setError(errorMessage(cause))
    }
  }

  return (
    <>
      <form className="commitment-form" onSubmit={handleSubmit}>
        <label className="field">
          <span>Active project limit</span>
          <input
            type="number"
            min={1}
            max={50}
            value={activeLimit}
            onChange={(event) => setActiveLimit(event.target.value)}
          />
        </label>
        <label className="field">
          <span>Daily capacity (minutes)</span>
          <input
            type="number"
            min={1}
            max={1440}
            step="any"
            value={capacity}
            onChange={(event) => setCapacity(event.target.value)}
          />
        </label>
        <button
          type="submit"
          className="btn btn--ghost btn--small"
          disabled={pending}
        >
          {pending ? 'Saving…' : 'Save limits'}
        </button>
      </form>

      {error ? (
        <p className="form-error" role="alert">
          {error}
        </p>
      ) : null}
    </>
  )
}

export function OverviewPage() {
  const [period, setPeriod] = useState<Period>(7)

  const load = useCallback(async (): Promise<OverviewData> => {
    const [overview, guard, settings] = await Promise.all([
      api.getOverview(period),
      api.getProjectGuard(),
      api.getCommitmentSettings(),
    ])
    return { overview, guard, settings }
  }, [period])

  const { data, loading, error, reload } = useApiData(load)
  const [settingsPending, setSettingsPending] = useState(false)
  const [settingsError, setSettingsError] = useState<string | null>(null)
  const [momentumPending, setMomentumPending] = useState(false)

  const settings = data?.settings ?? null

  async function toggleMomentum(enabled: boolean) {
    setMomentumPending(true)
    setSettingsError(null)
    try {
      await api.updateCommitmentSettings({ momentum_enabled: enabled })
      reload()
    } catch (cause) {
      setSettingsError(errorMessage(cause))
    } finally {
      setMomentumPending(false)
    }
  }

  async function saveLimits(limit: number, minutes: number) {
    setSettingsPending(true)
    try {
      await api.updateCommitmentSettings({
        active_project_limit: limit,
        daily_capacity_minutes: minutes,
      })
      reload()
    } finally {
      setSettingsPending(false)
    }
  }

  function renderRecentPlan(plan: PlanSummary) {
    return (
      <Link
        key={plan.plan_date}
        className="history-row history-row--link"
        to={`/plan/${plan.plan_date}`}
      >
        <span className="history-row__date">
          {formatShortDate(plan.plan_date)}
        </span>
        <span className="history-row__body">
          <span className="history-row__title">
            {plan.is_rest_day
              ? 'Rest day'
              : plan.mit_title ?? 'No most important task'}
          </span>
          <span className="history-row__meta">
            {plan.task_count} {plan.task_count === 1 ? 'task' : 'tasks'}
            {plan.planned_minutes > 0
              ? ` · ${formatMinutes(plan.planned_minutes)}`
              : ''}
          </span>
        </span>
        <OutcomeBadge state={plan.outcome_state} />
      </Link>
    )
  }

  return (
    <div className="page">
      <div className="page-head-row">
        <header className="today-header">
          <p className="today-header__date">A gentle look back</p>
          <h1 className="today-header__greeting">Overview</h1>
        </header>
        <ViewSwitch />
      </div>

      <div className="chips" role="group" aria-label="Overview period">
        {PERIODS.map((days) => (
          <button
            key={days}
            type="button"
            className={period === days ? 'chip chip--active' : 'chip'}
            aria-pressed={period === days}
            onClick={() => setPeriod(days)}
          >
            Last {days} days
          </button>
        ))}
      </div>

      {loading && !data ? (
        <LoadingRows rows={4} />
      ) : error && !data ? (
        <ErrorBanner message={error} onRetry={reload} />
      ) : data ? (
        <>
          {error ? <ErrorBanner message={error} onRetry={reload} /> : null}

          <section className="stats" aria-label="Recent stats">
            <div className="stat-card">
              <span className="stat-card__value">
                {data.overview.stats.mits_kept}
                <span className="stat-card__unit">
                  /{data.overview.stats.mits_planned}
                </span>
              </span>
              <span className="stat-card__label">
                Most important tasks kept
              </span>
            </div>
            <div className="stat-card">
              <span className="stat-card__value">
                {data.overview.stats.tasks_completed}
              </span>
              <span className="stat-card__label">Planned tasks completed</span>
            </div>
            <div className="stat-card">
              <span className="stat-card__value">
                {data.overview.stats.plan_follow_through}
                <span className="stat-card__unit">%</span>
              </span>
              <span className="stat-card__label">Plan follow-through</span>
            </div>
            <div className="stat-card">
              <span className="stat-card__value">
                {formatMinuteCount(data.overview.stats.focus_minutes)}
              </span>
              <span className="stat-card__label">Focus time</span>
              <span className="stat-card__note">
                From completed focus sessions
              </span>
            </div>
          </section>

          {data.overview.focus_by_project.length > 0 ? (
            <section className="section" aria-label="Focus time by project">
              <div className="section__header">
                <h2>Focus by project</h2>
                <Link className="text-link" to="/focus">
                  Focus
                </Link>
              </div>
              <div className="focus-bars">
                {data.overview.focus_by_project.map((item) => {
                  const max = Math.max(
                    ...data.overview.focus_by_project.map(
                      (entry) => entry.minutes,
                    ),
                  )
                  const width =
                    max > 0
                      ? Math.max(4, Math.round((item.minutes / max) * 100))
                      : 0
                  return (
                    <div className="focus-bar-row" key={item.project_id}>
                      <div className="focus-bar-row__head">
                        <Link
                          className="focus-bar-row__title"
                          to={`/projects/${item.project_id}`}
                        >
                          {item.project_title}
                        </Link>
                        <span className="focus-bar-row__minutes">
                          {formatMinuteCount(item.minutes)}
                        </span>
                      </div>
                      <div className="focus-bar-row__track" aria-hidden="true">
                        <span
                          className="focus-bar-row__fill"
                          style={{ width: `${width}%` }}
                        />
                      </div>
                    </div>
                  )
                })}
              </div>
            </section>
          ) : null}

          {data.overview.momentum.enabled ? (
            <MomentumStrip momentum={data.overview.momentum} />
          ) : null}

          <section className="section">
            <div className="section__header">
              <h2>Momentum</h2>
            </div>
            <label className="toggle">
              <input
                type="checkbox"
                checked={settings?.momentum_enabled ?? false}
                disabled={momentumPending || settings === null}
                onChange={(event) => toggleMomentum(event.target.checked)}
              />
              <span>
                Keep a private momentum streak
                <span className="toggle__hint">
                  Off by default. Only you see the number.
                </span>
              </span>
            </label>
            <p className="quiet quiet--footnote">
              A day counts when your most important task is done, you declare a
              rest day, or a banked freeze covers it. Missing a day quietly
              starts again.
            </p>
          </section>

          <section className="section">
            <div className="section__header">
              <h2>Recent plans</h2>
              <Link className="text-link" to="/">
                Today
              </Link>
            </div>
            {data.overview.recent_plans.length === 0 ? (
              <EmptyState
                title="No plans in this window yet. Today is a good place to begin."
                action={
                  <Link className="btn btn--ghost" to="/">
                    Plan today
                  </Link>
                }
              />
            ) : (
              <div className="list">
                {data.overview.recent_plans.map(renderRecentPlan)}
              </div>
            )}
            <p className="quiet quiet--footnote">
              Past plans are read-only history. Open one to see what actually
              happened.
            </p>
          </section>

          <section className="section">
            <div className="section__header">
              <h2>Commitment</h2>
              <span className="section__count">
                {data.guard.active_count} of {data.guard.limit} active projects
              </span>
            </div>
            <p className="quiet">
              Small limits keep the plan honest. They warn gently and never
              block edits, completion, or deletion.
            </p>

            {data.guard.active_projects.length > 0 ? (
              <div className="guard-list">
                {data.guard.active_projects.map((project) => (
                  <Link
                    key={project.id}
                    className="guard-chip"
                    to={`/projects/${project.id}`}
                  >
                    {project.title}
                  </Link>
                ))}
              </div>
            ) : null}

            <LimitsForm
              key={`${settings?.active_project_limit ?? 0}:${settings?.daily_capacity_minutes ?? 0}`}
              settings={
                settings ?? {
                  active_project_limit: 3,
                  daily_capacity_minutes: 180,
                  momentum_enabled: false,
                  timezone: 'UTC',
                  week_start: 0,
                }
              }
              pending={settingsPending}
              onSave={saveLimits}
            />

            {settingsError ? (
              <p className="form-error" role="alert">
                {settingsError}
              </p>
            ) : null}
          </section>
        </>
      ) : null}
    </div>
  )
}
