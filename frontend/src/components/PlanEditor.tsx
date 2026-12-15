import { useState } from 'react'
import { CapacityBar } from './CapacityBar'
import { ErrorBanner } from './ErrorBanner'
import { CheckIcon, CloseIcon, PlusIcon, StarIcon } from './Icons'
import { errorMessage } from '../services/api'
import type {
  CarryForwardItem,
  Plan,
  PlanUpsertInput,
  Task,
  TaskStatus,
} from '../types/models'

interface DraftItem {
  taskId: number
  title: string
  projectTitle: string | null
  minutes: number | null
  isMit: boolean
  status: TaskStatus | null
}

function toDraft(plan: Plan | null): DraftItem[] {
  if (!plan) {
    return []
  }
  return plan.items
    .filter(
      (item): item is typeof item & { task_id: number } =>
        item.task_id !== null,
    )
    .map((item) => ({
      taskId: item.task_id,
      title: item.task_title,
      projectTitle: item.project_title,
      minutes: item.planned_minutes,
      isMit: item.is_mit,
      status: item.task_status,
    }))
}

interface PlanEditorProps {
  plan: Plan | null
  tasks: Task[]
  projectNames: Map<number, string>
  capacityMinutes: number
  carryCandidates: CarryForwardItem[]
  onSave: (payload: PlanUpsertInput) => Promise<void>
  onToggleTask: (taskId: number, completed: boolean) => Promise<void>
  onCarryForward: () => Promise<void>
}

export function PlanEditor({
  plan,
  tasks,
  projectNames,
  capacityMinutes,
  carryCandidates,
  onSave,
  onToggleTask,
  onCarryForward,
}: PlanEditorProps) {
  const [draft, setDraft] = useState<DraftItem[]>(() => toDraft(plan))
  const [restDay, setRestDay] = useState(plan?.is_rest_day ?? false)
  const [picker, setPicker] = useState('')
  const [saving, setSaving] = useState(false)
  const [carrying, setCarrying] = useState(false)
  const [pendingTaskId, setPendingTaskId] = useState<number | null>(null)
  const [error, setError] = useState<string | null>(null)

  const available = tasks.filter(
    (task) =>
      task.status !== 'Completed' &&
      !draft.some((item) => item.taskId === task.id),
  )
  const plannedMinutes = draft.reduce(
    (total, item) => total + (item.minutes ?? 0),
    0,
  )
  const overCapacity = plannedMinutes > capacityMinutes
  const mit = draft.find((item) => item.isMit) ?? null

  function addTask() {
    if (picker === '') {
      return
    }
    const task = tasks.find((candidate) => candidate.id === Number(picker))
    if (!task) {
      return
    }
    setDraft((current) => [
      ...current,
      {
        taskId: task.id,
        title: task.title,
        projectTitle:
          task.project_id === null
            ? null
            : projectNames.get(task.project_id) ?? null,
        minutes: task.effective_estimated_minutes,
        isMit: false,
        status: task.status,
      },
    ])
    setPicker('')
    setError(null)
  }

  function removeTask(taskId: number) {
    setDraft((current) => current.filter((item) => item.taskId !== taskId))
    setError(null)
  }

  function toggleMit(taskId: number) {
    setDraft((current) =>
      current.map((item) => ({
        ...item,
        isMit: item.taskId === taskId ? !item.isMit : false,
      })),
    )
  }

  function setMinutes(taskId: number, value: string) {
    const parsed = value === '' ? null : Number(value)
    setDraft((current) =>
      current.map((item) =>
        item.taskId === taskId ? { ...item, minutes: parsed } : item,
      ),
    )
  }

  async function toggleComplete(item: DraftItem) {
    const completed = item.status !== 'Completed'
    const previousStatus = item.status
    setError(null)
    setPendingTaskId(item.taskId)
    setDraft((current) =>
      current.map((entry) =>
        entry.taskId === item.taskId
          ? { ...entry, status: completed ? 'Completed' : 'Todo' }
          : entry,
      ),
    )
    try {
      await onToggleTask(item.taskId, completed)
    } catch (cause) {
      setDraft((current) =>
        current.map((entry) =>
          entry.taskId === item.taskId
            ? { ...entry, status: previousStatus }
            : entry,
        ),
      )
      setError(errorMessage(cause))
    } finally {
      setPendingTaskId(null)
    }
  }

  async function handleSave() {
    setSaving(true)
    setError(null)
    try {
      await onSave({
        is_rest_day: restDay,
        items: restDay
          ? []
          : draft.map((item) => ({
              task_id: item.taskId,
              planned_minutes:
                item.minutes !== null && item.minutes > 0
                  ? item.minutes
                  : null,
              is_mit: item.isMit,
            })),
      })
    } catch (cause) {
      setError(errorMessage(cause))
    } finally {
      setSaving(false)
    }
  }

  async function handleCarryForward() {
    setCarrying(true)
    setError(null)
    try {
      await onCarryForward()
    } catch (cause) {
      setError(errorMessage(cause))
    } finally {
      setCarrying(false)
    }
  }

  return (
    <section className="plan" aria-label="Today's plan">
      <div className="section__header">
        <h2>Today’s plan</h2>
        {restDay ? (
          <span className="pill pill--rest">Rest day</span>
        ) : (
          <span className="section__count">
            {draft.length} {draft.length === 1 ? 'task' : 'tasks'}
          </span>
        )}
      </div>

      {error ? <ErrorBanner message={error} /> : null}

      {carryCandidates.length > 0 && !restDay ? (
        <div className="carry-banner">
          <p>
            {carryCandidates.length}{' '}
            {carryCandidates.length === 1 ? 'task was' : 'tasks were'} left
            unfinished in your last plan.
          </p>
          <button
            type="button"
            className="btn btn--ghost btn--small"
            onClick={handleCarryForward}
            disabled={carrying}
          >
            {carrying ? 'Bringing forward…' : 'Bring forward'}
          </button>
        </div>
      ) : null}

      {restDay ? (
        <div className="rest-card">
          <p className="rest-card__title">Rest is part of the plan today.</p>
          <p className="quiet">
            Nothing to check off. Yesterday’s history stays as it was.
          </p>
          <button
            type="button"
            className="btn btn--ghost btn--small"
            onClick={() => setRestDay(false)}
          >
            Plan a task instead
          </button>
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
                <label className="check">
                  <input
                    type="checkbox"
                    checked={mit.status === 'Completed'}
                    disabled={pendingTaskId === mit.taskId}
                    onChange={() => toggleComplete(mit)}
                    aria-label={
                      mit.status === 'Completed'
                        ? `Mark most important task "${mit.title}" as not complete`
                        : `Mark most important task "${mit.title}" as complete`
                    }
                  />
                  <span className="check__box" aria-hidden="true">
                    <CheckIcon size={14} />
                  </span>
                </label>
              </div>
              <p
                className={
                  mit.status === 'Completed'
                    ? 'mit-card__title mit-card__title--done'
                    : 'mit-card__title'
                }
              >
                {mit.title}
              </p>
            </div>
          ) : (
            <p className="quiet">
              {draft.length > 0
                ? 'Pick one task below as the one that matters most.'
                : 'Choose one thing that would make today count.'}
            </p>
          )}

          <CapacityBar
            planned={plannedMinutes}
            capacity={capacityMinutes}
            over={overCapacity}
          />

          {draft.length > 0 ? (
            <div className="plan-list">
              {draft.map((item) => (
                <div
                  key={item.taskId}
                  className={
                    item.isMit ? 'plan-row plan-row--mit' : 'plan-row'
                  }
                >
                  <label className="check">
                    <input
                      type="checkbox"
                      checked={item.status === 'Completed'}
                      disabled={pendingTaskId === item.taskId}
                      onChange={() => toggleComplete(item)}
                      aria-label={
                        item.status === 'Completed'
                          ? `Mark "${item.title}" as not complete`
                          : `Mark "${item.title}" as complete`
                      }
                    />
                    <span className="check__box" aria-hidden="true">
                      <CheckIcon size={14} />
                    </span>
                  </label>

                  <div className="plan-row__body">
                    <span
                      className={
                        item.status === 'Completed'
                          ? 'plan-row__title plan-row__title--done'
                          : 'plan-row__title'
                      }
                    >
                      {item.title}
                    </span>
                    {item.projectTitle ? (
                      <span className="plan-row__project">
                        {item.projectTitle}
                      </span>
                    ) : null}
                  </div>

                  <label className="plan-row__minutes">
                    <span className="sr-only">
                      Planned minutes for {item.title}
                    </span>
                    <input
                      type="number"
                      min={1}
                      step={1}
                      value={item.minutes ?? ''}
                      placeholder="—"
                      onChange={(event) =>
                        setMinutes(item.taskId, event.target.value)
                      }
                    />
                    <span aria-hidden="true">m</span>
                  </label>

                  <button
                    type="button"
                    className={
                      item.isMit ? 'mit-button mit-button--on' : 'mit-button'
                    }
                    aria-pressed={item.isMit}
                    aria-label={
                      item.isMit
                        ? `Unmark "${item.title}" as most important`
                        : `Make "${item.title}" the most important task`
                    }
                    title="Most important task"
                    onClick={() => toggleMit(item.taskId)}
                  >
                    <StarIcon size={16} />
                  </button>

                  <button
                    type="button"
                    className="icon-button"
                    aria-label={`Remove "${item.title}" from today's plan`}
                    onClick={() => removeTask(item.taskId)}
                  >
                    <CloseIcon size={16} />
                  </button>
                </div>
              ))}
            </div>
          ) : (
            <p className="quiet">
              A plan with one task is a good plan. Add one below.
            </p>
          )}

          <div className="plan-add">
            <label className="sr-only" htmlFor="plan-add-task">
              Add a task to today’s plan
            </label>
            <select
              id="plan-add-task"
              value={picker}
              onChange={(event) => setPicker(event.target.value)}
            >
              <option value="">Choose a task to add…</option>
              {available.map((task) => (
                <option key={task.id} value={task.id}>
                  {task.title}
                </option>
              ))}
            </select>
            <button
              type="button"
              className="btn btn--ghost btn--small"
              onClick={addTask}
              disabled={picker === ''}
            >
              <PlusIcon size={16} />
              Add
            </button>
          </div>
        </>
      )}

      <div className="plan__actions">
        <button
          type="button"
          className="btn btn--primary"
          onClick={handleSave}
          disabled={saving}
        >
          {saving ? 'Saving…' : plan ? 'Save plan' : 'Save today’s plan'}
        </button>
        <button
          type="button"
          className="btn btn--ghost btn--small"
          onClick={() => {
            setRestDay((current) => !current)
            setError(null)
          }}
        >
          {restDay ? 'Undo rest day' : 'Take a rest day'}
        </button>
        <p className="quiet quiet--footnote plan__hint">
          {restDay
            ? 'Saving will clear today’s items. History stays untouched.'
            : 'Minutes are a gentle estimate, not a target.'}
        </p>
      </div>
    </section>
  )
}
