import { useCallback, useMemo, useState } from 'react'
import type { FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { ErrorBanner } from '../components/ErrorBanner'
import { LoadingRows } from '../components/LoadingRows'
import { MomentumStrip } from '../components/MomentumStrip'
import { PlanEditor } from '../components/PlanEditor'
import { PlusIcon } from '../components/Icons'
import { ViewSwitch } from '../components/ViewSwitch'
import { useApiData } from '../hooks/useApiData'
import { api, ApiError, errorMessage } from '../services/api'
import type {
  CarryForwardItem,
  CommitmentSettings,
  Momentum,
  Plan,
  PlanUpsertInput,
  Project,
  ProjectGuard,
  Task,
} from '../types/models'
import {
  formatLongDate,
  greetingFor,
  localDateString,
} from '../utils/format'

interface TodayData {
  plan: Plan | null
  carry: CarryForwardItem[]
  tasks: Task[]
  projects: Project[]
  momentum: Momentum
  guard: ProjectGuard
  settings: CommitmentSettings
}

export function TodayPage() {
  const today = localDateString()

  const load = useCallback(async (): Promise<TodayData> => {
    const [tasks, projects, momentum, guard, settings] = await Promise.all([
      api.listTasks({ sort: 'due_date' }),
      api.listProjects(),
      api.getMomentum(),
      api.getProjectGuard(),
      api.getCommitmentSettings(),
    ])

    let plan: Plan | null = null
    try {
      plan = await api.getPlan(today)
    } catch (cause) {
      if (!(cause instanceof ApiError) || cause.status !== 404) {
        throw cause
      }
    }

    const carry = await api
      .getCarryForward(today)
      .catch((): CarryForwardItem[] => [])

    return { plan, carry, tasks, projects, momentum, guard, settings }
  }, [today])

  const { data, loading, error, reload } = useApiData(load)
  const [title, setTitle] = useState('')
  const [pending, setPending] = useState(false)
  const [actionError, setActionError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)

  const projectNames = useMemo(
    () =>
      new Map(
        (data?.projects ?? []).map((project) => [project.id, project.title]),
      ),
    [data],
  )

  const planKey = data?.plan
    ? `${data.plan.id}:${data.plan.updated_at}`
    : 'new'

  async function handleQuickAdd(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const trimmed = title.trim()
    if (!trimmed) {
      return
    }

    setPending(true)
    setActionError(null)
    setNotice(null)
    try {
      await api.createTask({ title: trimmed, due_date: today })
      setTitle('')
      reload()
    } catch (cause) {
      setActionError(errorMessage(cause))
    } finally {
      setPending(false)
    }
  }

  async function handleSavePlan(payload: PlanUpsertInput) {
    await api.savePlan(today, payload)
    setNotice('Saved. This is the plan for today.')
    reload()
  }

  async function handleToggleTask(taskId: number, completed: boolean) {
    await api.updateTask(taskId, {
      status: completed ? 'Completed' : 'Todo',
    })
    reload()
  }

  async function handleCarryForward() {
    await api.carryForward(today)
    setNotice('Brought forward. Yesterday is unchanged.')
    reload()
  }

  return (
    <div className="page">
      <div className="page-head-row">
        <header className="today-header">
          <p className="today-header__date">{formatLongDate()}</p>
          <h1 className="today-header__greeting">{greetingFor()}.</h1>
        </header>
        <ViewSwitch />
      </div>

      {loading && !data ? (
        <LoadingRows rows={5} />
      ) : (
        <>
          <form className="quick-add" onSubmit={handleQuickAdd}>
            <label className="sr-only" htmlFor="today-quick-add">
              Capture a task for today
            </label>
            <input
              id="today-quick-add"
              value={title}
              onChange={(event) => setTitle(event.target.value)}
              placeholder="Capture a task for today…"
              maxLength={200}
              autoComplete="off"
            />
            <button
              type="submit"
              className="btn btn--primary"
              disabled={pending || title.trim() === ''}
            >
              <PlusIcon size={18} />
              {pending ? 'Adding…' : 'Add'}
            </button>
          </form>

          {actionError ? <ErrorBanner message={actionError} /> : null}
          {error ? <ErrorBanner message={error} onRetry={reload} /> : null}
          {notice ? (
            <p className="notice" role="status">
              {notice}
            </p>
          ) : null}

          <PlanEditor
            key={planKey}
            plan={data?.plan ?? null}
            tasks={data?.tasks ?? []}
            projectNames={projectNames}
            capacityMinutes={
              data?.settings.daily_capacity_minutes ??
              data?.plan?.capacity_minutes ??
              180
            }
            carryCandidates={data?.carry ?? []}
            onSave={handleSavePlan}
            onToggleTask={handleToggleTask}
            onCarryForward={handleCarryForward}
          />

          {data ? <MomentumStrip momentum={data.momentum} /> : null}

          {data ? (
            <p className="quiet quiet--footnote">
              {data.guard.active_count} of {data.guard.limit} active projects.
              Keep the list short. <Link className="text-link" to="/projects">Open projects</Link>
            </p>
          ) : null}
        </>
      )}
    </div>
  )
}
