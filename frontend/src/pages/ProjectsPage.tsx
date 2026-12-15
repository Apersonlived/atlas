import { useCallback, useState } from 'react'
import { Link } from 'react-router-dom'
import { ConfirmDialog } from '../components/ConfirmDialog'
import { EmptyState } from '../components/EmptyState'
import { ErrorBanner } from '../components/ErrorBanner'
import { LoadingRows } from '../components/LoadingRows'
import { Modal } from '../components/Modal'
import { PageHeader } from '../components/PageHeader'
import { PlusIcon } from '../components/Icons'
import { PriorityLabel } from '../components/PriorityLabel'
import { ProgressBar } from '../components/ProgressBar'
import { ProjectForm } from '../components/ProjectForm'
import { RowMenu } from '../components/RowMenu'
import { StatusPill } from '../components/StatusPill'
import { PRIORITIES, PROJECT_STATUSES } from '../constants'
import { useApiData } from '../hooks/useApiData'
import { api } from '../services/api'
import type {
  Priority,
  Project,
  ProjectSort,
  ProjectStatus,
} from '../types/models'
import { formatShortDate } from '../utils/format'

type StatusFilter = ProjectStatus | 'All'
type PriorityFilter = Priority | 'All'

export function ProjectsPage() {
  const [statusFilter, setStatusFilter] = useState<StatusFilter>('All')
  const [priorityFilter, setPriorityFilter] =
    useState<PriorityFilter>('All')
  const [sort, setSort] = useState<ProjectSort>('recent')

  const load = useCallback(() => {
    return Promise.all([
      api.listProjects({
        status: statusFilter === 'All' ? undefined : statusFilter,
        priority: priorityFilter === 'All' ? undefined : priorityFilter,
        sort,
      }),
      api.getProjectGuard().catch(() => null),
    ]).then(([projects, guard]) => ({ projects, guard }))
  }, [statusFilter, priorityFilter, sort])

  const { data, loading, error, reload } = useApiData(load)
  const [formOpen, setFormOpen] = useState(false)
  const [editing, setEditing] = useState<Project | null>(null)
  const [deleting, setDeleting] = useState<Project | null>(null)

  const projects = data?.projects ?? []
  const guard = data?.guard ?? null
  const filtered = statusFilter !== 'All' || priorityFilter !== 'All'

  function openCreate() {
    setEditing(null)
    setFormOpen(true)
  }

  function openEdit(project: Project) {
    setEditing(project)
    setFormOpen(true)
  }

  async function handleSaved() {
    setFormOpen(false)
    setEditing(null)
    reload()
  }

  async function handleDelete() {
    if (!deleting) {
      return
    }
    await api.deleteProject(deleting.id)
    setDeleting(null)
    reload()
  }

  return (
    <div className="page">
      <PageHeader title="Projects" count={projects.length}>
        <button type="button" className="btn btn--primary" onClick={openCreate}>
          <PlusIcon size={18} />
          New project
        </button>
      </PageHeader>

      <div className="toolbar">
        <div className="chips" role="group" aria-label="Filter by status">
          {(['All', ...PROJECT_STATUSES] as StatusFilter[]).map((value) => (
            <button
              key={value}
              type="button"
              className={
                statusFilter === value ? 'chip chip--active' : 'chip'
              }
              aria-pressed={statusFilter === value}
              onClick={() => setStatusFilter(value)}
            >
              {value}
            </button>
          ))}
        </div>

        <div className="toolbar__selects">
          <label className="select-label">
            <span>Priority</span>
            <select
              value={priorityFilter}
              onChange={(event) =>
                setPriorityFilter(event.target.value as PriorityFilter)
              }
            >
              <option value="All">All</option>
              {PRIORITIES.map((value) => (
                <option key={value} value={value}>
                  {value}
                </option>
              ))}
            </select>
          </label>

          <label className="select-label">
            <span>Sort</span>
            <select
              value={sort}
              onChange={(event) =>
                setSort(event.target.value as ProjectSort)
              }
            >
              <option value="recent">Recently updated</option>
              <option value="target_date">Target date</option>
              <option value="priority">Priority</option>
            </select>
          </label>
        </div>
      </div>

      {error ? <ErrorBanner message={error} onRetry={reload} /> : null}

      {guard?.at_limit ? (
        <div className="guard-banner" role="status">
          <p>
            You have <strong>{guard.active_count}</strong> active projects —
            your limit of <strong>{guard.limit}</strong>.
          </p>
          <p className="quiet">
            Archive or pause one, or start this as Planned. Edits and
            completion are never blocked.
          </p>
        </div>
      ) : null}

      {loading && !data ? (
        <LoadingRows rows={4} />
      ) : projects.length === 0 ? (
        filtered ? (
          <EmptyState
            title="No projects match these filters."
            action={
              <button
                type="button"
                className="btn btn--ghost"
                onClick={() => {
                  setStatusFilter('All')
                  setPriorityFilter('All')
                }}
              >
                Clear filters
              </button>
            }
          />
        ) : (
          <EmptyState
            title="No projects yet. A project is just an outcome with a name."
            action={
              <button
                type="button"
                className="btn btn--ghost"
                onClick={openCreate}
              >
                New project
              </button>
            }
          />
        )
      ) : (
        <div className="list">
          {projects.map((project) => (
            <div className="project-row" key={project.id}>
              <Link
                className="project-row__main"
                to={`/projects/${project.id}`}
              >
                <div className="project-row__heading">
                  <h2 className="project-row__title">{project.title}</h2>
                  <StatusPill status={project.status} />
                </div>
                {project.description ? (
                  <p className="project-row__description">
                    {project.description}
                  </p>
                ) : null}
                <div className="project-row__meta">
                  <span>
                    {project.completed_task_count}/{project.task_count} tasks
                  </span>
                  {project.target_date ? (
                    <span>Target {formatShortDate(project.target_date)}</span>
                  ) : null}
                  <PriorityLabel priority={project.priority} />
                </div>
                <ProgressBar
                  completed={project.completed_task_count}
                  total={project.task_count}
                />
              </Link>
              <RowMenu
                label={`Actions for ${project.title}`}
                items={[
                  {
                    label: 'Edit project',
                    onSelect: () => openEdit(project),
                  },
                  {
                    label: 'Delete project',
                    danger: true,
                    onSelect: () => setDeleting(project),
                  },
                ]}
              />
            </div>
          ))}
        </div>
      )}

      <Modal
        open={formOpen}
        title={editing ? 'Edit project' : 'New project'}
        onClose={() => {
          setFormOpen(false)
          setEditing(null)
        }}
      >
        <ProjectForm
          project={editing ?? undefined}
          onSaved={handleSaved}
          onCancel={() => {
            setFormOpen(false)
            setEditing(null)
          }}
        />
      </Modal>

      <ConfirmDialog
        open={deleting !== null}
        title="Delete project"
        message={
          deleting
            ? `Delete "${deleting.title}"? Its ${deleting.task_count} ${
                deleting.task_count === 1 ? 'task' : 'tasks'
              } will become standalone tasks. Nothing else is deleted.`
            : ''
        }
        confirmLabel="Delete project"
        onCancel={() => setDeleting(null)}
        onConfirm={handleDelete}
      />
    </div>
  )
}
