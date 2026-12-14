import { useCallback, useState } from 'react'
import type { FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { EmptyState } from '../components/EmptyState'
import { ErrorBanner } from '../components/ErrorBanner'
import { LoadingRows } from '../components/LoadingRows'
import { PlusIcon } from '../components/Icons'
import { ProgressBar } from '../components/ProgressBar'
import { StatusPill } from '../components/StatusPill'
import { TaskRow } from '../components/TaskRow'
import { useApiData } from '../hooks/useApiData'
import { api, errorMessage } from '../services/api'
import type { Project, Task } from '../types/models'
import {
  formatLongDate,
  greetingFor,
  localDateString,
} from '../utils/format'

interface TodayData {
  projects: Project[]
  tasks: Task[]
}

export function TodayPage() {
  const load = useCallback(async (): Promise<TodayData> => {
    const [projects, tasks] = await Promise.all([
      api.listProjects(),
      api.listTasks({ sort: 'due_date' }),
    ])
    return { projects, tasks }
  }, [])

  const { data, loading, error, reload } = useApiData(load)
  const [title, setTitle] = useState('')
  const [pending, setPending] = useState(false)
  const [actionError, setActionError] = useState<string | null>(null)

  const projects = data?.projects ?? []
  const tasks = data?.tasks ?? []
  const today = localDateString()

  const attention = tasks
    .filter(
      (task) =>
        task.status !== 'Completed' &&
        task.due_date !== null &&
        task.due_date <= today,
    )
    .slice(0, 5)

  const activeProjects = projects
    .filter((project) => project.status === 'Active')
    .slice(0, 3)

  const projectNames = new Map(
    projects.map((project) => [project.id, project.title]),
  )

  async function handleQuickAdd(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const trimmed = title.trim()
    if (!trimmed) {
      return
    }

    setPending(true)
    setActionError(null)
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

  async function handleToggle(task: Task) {
    setActionError(null)
    try {
      await api.updateTask(task.id, {
        status: task.status === 'Completed' ? 'Todo' : 'Completed',
      })
      reload()
    } catch (cause) {
      setActionError(errorMessage(cause))
    }
  }

  return (
    <div className="page">
      <header className="today-header">
        <p className="today-header__date">{formatLongDate()}</p>
        <h1 className="today-header__greeting">{greetingFor()}.</h1>
      </header>

      <form className="quick-add" onSubmit={handleQuickAdd}>
        <label className="sr-only" htmlFor="today-quick-add">
          Add a task for today
        </label>
        <input
          id="today-quick-add"
          value={title}
          onChange={(event) => setTitle(event.target.value)}
          placeholder="Add a task for today…"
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

      {loading && !data ? (
        <LoadingRows rows={5} />
      ) : (
        <>
          <section className="section">
            <div className="section__header">
              <h2>Needs attention</h2>
              {attention.length > 0 ? (
                <Link className="text-link" to="/tasks">
                  View all
                </Link>
              ) : null}
            </div>
            {attention.length > 0 ? (
              <div className="list">
                {attention.map((task) => (
                  <TaskRow
                    key={task.id}
                    task={task}
                    projectName={
                      task.project_id !== null
                        ? projectNames.get(task.project_id)
                        : null
                    }
                    onToggle={handleToggle}
                  />
                ))}
              </div>
            ) : (
              <p className="quiet">Nothing is overdue or due today.</p>
            )}
          </section>

          <section className="section">
            <div className="section__header">
              <h2>Active projects</h2>
              {projects.length > 0 ? (
                <Link className="text-link" to="/projects">
                  All projects
                </Link>
              ) : null}
            </div>

            {projects.length === 0 ? (
              <EmptyState
                title="Let's give the day a shape. Start with one project."
                action={
                  <Link className="btn btn--ghost" to="/projects">
                    Create a project
                  </Link>
                }
              />
            ) : activeProjects.length > 0 ? (
              <div className="project-strip">
                {activeProjects.map((project) => (
                  <Link
                    className="project-card"
                    key={project.id}
                    to={`/projects/${project.id}`}
                  >
                    <div className="project-card__top">
                      <span className="project-card__title">
                        {project.title}
                      </span>
                      <StatusPill status={project.status} />
                    </div>
                    <span className="project-card__meta">
                      {project.completed_task_count}/{project.task_count} tasks
                    </span>
                    <ProgressBar
                      completed={project.completed_task_count}
                      total={project.task_count}
                    />
                  </Link>
                ))}
              </div>
            ) : (
              <p className="quiet">
                No active projects right now. Pick one in{' '}
                <Link className="text-link" to="/projects">
                  Projects
                </Link>{' '}
                when you are ready.
              </p>
            )}
          </section>

          <p className="quiet quiet--footnote">
            Daily planning arrives in the next milestone.
          </p>
        </>
      )}
    </div>
  )
}
