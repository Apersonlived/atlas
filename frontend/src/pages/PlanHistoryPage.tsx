import { useCallback } from 'react'
import { Link, useParams } from 'react-router-dom'
import { EmptyState } from '../components/EmptyState'
import { ErrorBanner } from '../components/ErrorBanner'
import { LoadingRows } from '../components/LoadingRows'
import { OutcomeBadge } from '../components/OutcomeBadge'
import { ArrowLeftIcon, CheckIcon, StarIcon } from '../components/Icons'
import { useApiData } from '../hooks/useApiData'
import { api } from '../services/api'
import type { Plan, PlanSummary } from '../types/models'
import {
  formatMinutes,
  localDateString,
  parseDateOnly,
} from '../utils/format'

interface PlanHistoryData {
  plan: Plan
  summary: PlanSummary
}

function formatHistoryDate(value: string): string {
  return new Intl.DateTimeFormat(undefined, {
    weekday: 'long',
    month: 'long',
    day: 'numeric',
    year: 'numeric',
  }).format(parseDateOnly(value))
}

export function PlanHistoryPage() {
  const { date = '' } = useParams()

  const load = useCallback(async (): Promise<PlanHistoryData> => {
    const [plan, summary] = await Promise.all([
      api.getPlan(date),
      api.getPlanSummary(date),
    ])
    return { plan, summary }
  }, [date])

  const { data, loading, error, errorStatus, reload } = useApiData(load)

  if (loading && !data) {
    return (
      <div className="page">
        <Link className="back-link" to="/overview">
          <ArrowLeftIcon size={18} />
          Overview
        </Link>
        <LoadingRows rows={4} />
      </div>
    )
  }

  if (error && errorStatus === 404) {
    return (
      <div className="page">
        <Link className="back-link" to="/overview">
          <ArrowLeftIcon size={18} />
          Overview
        </Link>
        <EmptyState
          title={`No plan was made for ${formatHistoryDate(date)}.`}
          action={
            <Link className="btn btn--ghost" to="/overview">
              Back to overview
            </Link>
          }
        />
      </div>
    )
  }

  if (error || !data) {
    return (
      <div className="page">
        <Link className="back-link" to="/overview">
          <ArrowLeftIcon size={18} />
          Overview
        </Link>
        <ErrorBanner
          message={error ?? 'That plan could not be loaded.'}
          onRetry={reload}
        />
      </div>
    )
  }

  const { plan, summary } = data
  const isToday = plan.plan_date === localDateString()
  const mit = plan.items.find((item) => item.is_mit) ?? null

  return (
    <div className="page">
      <Link className="back-link" to="/overview">
        <ArrowLeftIcon size={18} />
        Overview
      </Link>

      <header className="history-header">
        <p className="today-header__date">
          {isToday ? 'Today’s plan' : 'A day from your history'}
        </p>
        <h1 className="history-header__title">
          {formatHistoryDate(plan.plan_date)}
        </h1>
        <div className="history-header__meta">
          <OutcomeBadge state={summary.outcome_state} />
          <span>
            {plan.task_count} {plan.task_count === 1 ? 'task' : 'tasks'}
          </span>
          {plan.planned_minutes > 0 ? (
            <span>{formatMinutes(plan.planned_minutes)} planned</span>
          ) : null}
        </div>
      </header>

      {plan.read_only ? (
        <p className="quiet quiet--footnote">
          This is history. Past plans are read-only, so the record stays honest.
        </p>
      ) : (
        <p className="quiet quiet--footnote">
          This is today’s plan. <Link className="text-link" to="/">Open Today</Link>{' '}
          to change it.
        </p>
      )}

      {plan.is_rest_day ? (
        <div className="rest-card">
          <p className="rest-card__title">A rest day.</p>
          <p className="quiet">
            No tasks were planned. Rest counts just as quietly.
          </p>
        </div>
      ) : (
        <>
          {mit ? (
            <div className="mit-card">
              <div className="mit-card__row">
                <span className="mit-card__label">
                  <StarIcon size={16} />
                  Most important
                </span>
                {mit.task_status === 'Completed' ? (
                  <span className="mit-card__done">
                    <CheckIcon size={14} />
                    Done
                  </span>
                ) : null}
              </div>
              <p
                className={
                  mit.task_status === 'Completed'
                    ? 'mit-card__title mit-card__title--done'
                    : 'mit-card__title'
                }
              >
                {mit.task_title}
              </p>
            </div>
          ) : (
            <p className="quiet">No most important task was chosen.</p>
          )}

          {plan.items.length > 0 ? (
            <div className="list">
              {plan.items.map((item) => (
                <div
                  className={
                    item.task_status === 'Completed'
                      ? 'history-row history-row--done'
                      : 'history-row'
                  }
                  key={item.id}
                >
                  <span className="history-row__check" aria-hidden="true">
                    {item.task_status === 'Completed' ? (
                      <CheckIcon size={15} />
                    ) : null}
                  </span>
                  <span className="history-row__body">
                    <span className="history-row__title">
                      {item.task_title}
                    </span>
                    <span className="history-row__meta">
                      {item.project_title ??
                        (item.task_id === null
                          ? 'Task deleted later'
                          : 'No project')}
                      {item.planned_minutes !== null
                        ? ` · ${formatMinutes(item.planned_minutes)}`
                        : ''}
                    </span>
                  </span>
                  {item.is_mit ? (
                    <span className="badge badge--mit">Most important</span>
                  ) : null}
                </div>
              ))}
            </div>
          ) : (
            <p className="quiet">No tasks were added to this plan.</p>
          )}
        </>
      )}
    </div>
  )
}
