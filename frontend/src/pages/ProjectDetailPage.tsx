import { useCallback, useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { ConfirmDialog } from '../components/ConfirmDialog'
import { EmptyState } from '../components/EmptyState'
import { ErrorBanner } from '../components/ErrorBanner'
import { LoadingRows } from '../components/LoadingRows'
import { Modal } from '../components/Modal'
import {
  ArrowLeftIcon,
  CheckIcon,
  PlusIcon,
} from '../components/Icons'
import { PriorityLabel } from '../components/PriorityLabel'
import { ProgressBar } from '../components/ProgressBar'
import { ProjectForm } from '../components/ProjectForm'
import { StatusPill } from '../components/StatusPill'
import { TaskForm } from '../components/TaskForm'
import { TaskRow } from '../components/TaskRow'
import { useApiData } from '../hooks/useApiData'
import { api, errorMessage } from '../services/api'
import type { Project, Task } from '../types/models'
import { formatShortDate, formatMinutes } from '../utils/format'

interface ProjectDetailData {
  project: Project
  tasks: Task[]
}

// Keep a subtask directly under its parent when both are visible.
function arrangeWithChildren(items: Task[]): Task[] {
  const ids = new Set(items.map((task) => task.id))
  const children = new Map<number, Task[]>()
  const roots: Task[] = []

  for (const item of items) {
    if (item.parent_task_id !== null && ids.has(item.parent_task_id)) {
      const siblings = children.get(item.parent_task_id) ?? []
      siblings.push(item)
      children.set(item.parent_task_id, siblings)
    } else {
      roots.push(item)
    }
  }

  const ordered: Task[] = []
  for (const root of roots) {
    ordered.push(root)
    for (const child of children.get(root.id) ?? []) {
      ordered.push(child)
    }
  }
  return ordered
}

export function ProjectDetailPage() {
  const { projectId } = useParams()
  const id = Number(projectId)
  const navigate = useNavigate()

  const load = useCallback(async (): Promise<ProjectDetailData> => {
    const [project, tasks] = await Promise.all([
      api.getProject(id),
      api.listProjectTasks(id, { sort: 'due_date' }),
    ])
    return { project, tasks }
  }, [id])

  const { data, loading, error, errorStatus, reload } = useApiData(load)
  const [editOpen, setEditOpen] = useState(false)
  const [deleteOpen, setDeleteOpen] = useState(false)
  const [newTaskOpen, setNewTaskOpen] = useState(false)
  const [newParent, setNewParent] = useState<Task | null>(null)
  const [editingTask, setEditingTask] = useState<Task | null>(null)
  const [deletingTask, setDeletingTask] = useState<Task | null>(null)
  const [quickTitle, setQuickTitle] = useState('')
  const [quickPending, setQuickPending] = useState(false)
  const [actionError, setActionError] = useState<string | null>(null)
  const [showCompleted, setShowCompleted] = useState(false)

  const project = data?.project ?? null
  const tasks = data?.tasks ?? []
  const openTasks = arrangeWithChildren(
    tasks.filter((task) => task.status !== 'Completed'),
  )
  const completedTasks = arrangeWithChildren(
    tasks.filter((task) => task.status === 'Completed'),
  )
  const plannedMinutes = tasks
    .filter((task) => task.status !== 'Completed' && task.parent_task_id === null)
    .reduce(
      (total, task) =>
        total + (task.effective_estimated_minutes ?? 0),
      0,
    )

  async function handleQuickAdd(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const title = quickTitle.trim()
    if (!title) {
      return
    }

    setQuickPending(true)
    setActionError(null)
    try {
      await api.createTask({ title, project_id: id })
      setQuickTitle('')
      reload()
    } catch (cause) {
      setActionError(errorMessage(cause))
    } finally {
      setQuickPending(false)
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

  function openNewTask(parent: Task | null = null) {
    setNewParent(parent)
    setNewTaskOpen(true)
  }

  async function handleDeleteProject() {
    if (!project) {
      return
    }
    await api.deleteProject(project.id)
    navigate('/projects')
  }

  async function handleDeleteTask() {
    if (!deletingTask) {
      return
    }
    await api.deleteTask(deletingTask.id)
    setDeletingTask(null)
    reload()
  }

  if (loading && !data) {
    return (
      <div className="page">
        <Link className="back-link" to="/projects">
          <ArrowLeftIcon size={18} />
          Projects
        </Link>
        <LoadingRows rows={4} />
      </div>
    )
  }

  if (error && errorStatus === 404) {
    return (
      <div className="page">
        <Link className="back-link" to="/projects">
          <ArrowLeftIcon size={18} />
          Projects
        </Link>
        <EmptyState
          title="This project is no longer here."
          action={
            <Link className="btn btn--primary" to="/projects">
              Back to projects
            </Link>
          }
        />
      </div>
    )
  }

  if (error || !project) {
    return (
      <div className="page">
        <Link className="back-link" to="/projects">
          <ArrowLeftIcon size={18} />
          Projects
        </Link>
        <ErrorBanner
          message={error ?? 'That project could not be loaded.'}
          onRetry={reload}
        />
      </div>
    )
  }

  return (
    <div className="page">
      <Link className="back-link" to="/projects">
        <ArrowLeftIcon size={18} />
        Projects
      </Link>

      <header className="detail-header">
        <div className="detail-header__top">
          <h1 className="detail-header__title">{project.title}</h1>
          <div className="detail-header__pills">
            <StatusPill status={project.status} />
            <PriorityLabel priority={project.priority} />
          </div>
        </div>

        {project.description ? (
          <p className="detail-header__description">{project.description}</p>
        ) : null}

        <div className="detail-header__meta">
          {project.start_date || project.target_date ? (
            <span>
              {project.start_date
                ? formatShortDate(project.start_date)
                : 'No start date'}{' '}
              →{' '}
              {project.target_date
                ? formatShortDate(project.target_date)
                : 'no target'}
            </span>
          ) : (
            <span>No dates set</span>
          )}
          <span>
            {project.completed_task_count} of {project.task_count} tasks complete
          </span>
          {plannedMinutes > 0 ? (
            <span>{formatMinutes(plannedMinutes)} planned</span>
          ) : null}
        </div>

        <ProgressBar
          completed={project.completed_task_count}
          total={project.task_count}
        />

        <div className="detail-header__actions">
          <button
            type="button"
            className="btn btn--ghost"
            onClick={() => setEditOpen(true)}
          >
            Edit project
          </button>
          <button
            type="button"
            className="btn btn--ghost btn--danger-text"
            onClick={() => setDeleteOpen(true)}
          >
            Delete project
          </button>
        </div>
      </header>

      {actionError ? <ErrorBanner message={actionError} /> : null}
      {error ? <ErrorBanner message={error} onRetry={reload} /> : null}

      <section className="section">
        <div className="section__header">
          <h2>Tasks</h2>
          <button
            type="button"
            className="btn btn--ghost btn--small"
            onClick={() => openNewTask()}
          >
            <PlusIcon size={16} />
            Add task
          </button>
        </div>

        <form className="quick-add quick-add--inline" onSubmit={handleQuickAdd}>
          <label className="sr-only" htmlFor="project-quick-add">
            Add a task to this project
          </label>
          <input
            id="project-quick-add"
            value={quickTitle}
            onChange={(event) => setQuickTitle(event.target.value)}
            placeholder="Add a task…"
            maxLength={200}
            autoComplete="off"
          />
          <button
            type="submit"
            className="btn btn--primary btn--small"
            disabled={quickPending || quickTitle.trim() === ''}
          >
            {quickPending ? 'Adding…' : 'Add'}
          </button>
        </form>

        {tasks.length === 0 ? (
          <EmptyState
            title="This project is empty. What's the first small step?"
            action={
              <button
                type="button"
                className="btn btn--primary"
                onClick={() => openNewTask()}
              >
                Add task
              </button>
            }
          />
        ) : (
          <>
            <div className="list">
              {openTasks.map((task) => (
                <TaskRow
                  key={task.id}
                  task={task}
                  onToggle={handleToggle}
                  onEdit={setEditingTask}
                  onDelete={setDeletingTask}
                  onAddSubtask={openNewTask}
                />
              ))}
            </div>

            {completedTasks.length > 0 ? (
              <div className="completed-group">
                <button
                  type="button"
                  className="completed-group__toggle"
                  aria-expanded={showCompleted}
                  onClick={() => setShowCompleted((current) => !current)}
                >
                  <CheckIcon size={16} />
                  Completed ({completedTasks.length})
                  <span className="completed-group__chevron" aria-hidden="true">
                    {showCompleted ? '⌃' : '⌄'}
                  </span>
                </button>
                {showCompleted ? (
                  <div className="list">
                    {completedTasks.map((task) => (
                      <TaskRow
                        key={task.id}
                        task={task}
                        onToggle={handleToggle}
                        onEdit={setEditingTask}
                        onDelete={setDeletingTask}
                        onAddSubtask={openNewTask}
                      />
                    ))}
                  </div>
                ) : null}
              </div>
            ) : null}
          </>
        )}
      </section>

      <Modal
        open={editOpen}
        title="Edit project"
        onClose={() => setEditOpen(false)}
      >
        <ProjectForm
          project={project}
          onSaved={() => {
            setEditOpen(false)
            reload()
          }}
          onCancel={() => setEditOpen(false)}
        />
      </Modal>

      <Modal
        open={newTaskOpen}
        title={newParent ? 'New subtask' : 'New task'}
        onClose={() => {
          setNewTaskOpen(false)
          setNewParent(null)
        }}
      >
        {newTaskOpen ? (
          <TaskForm
            projects={[project]}
            tasks={tasks}
            defaultProjectId={project.id}
            defaultParentTaskId={newParent?.id}
            onSaved={() => {
              setNewTaskOpen(false)
              setNewParent(null)
              reload()
            }}
            onCancel={() => {
              setNewTaskOpen(false)
              setNewParent(null)
            }}
          />
        ) : null}
      </Modal>

      <Modal
        open={editingTask !== null}
        title="Edit task"
        onClose={() => setEditingTask(null)}
      >
        {editingTask ? (
          <TaskForm
            task={editingTask}
            projects={[project]}
            tasks={tasks}
            onSaved={() => {
              setEditingTask(null)
              reload()
            }}
            onCancel={() => setEditingTask(null)}
          />
        ) : null}
      </Modal>

      <ConfirmDialog
        open={deleteOpen}
        title="Delete project"
        message={`Delete "${project.title}"? Its ${project.task_count} ${
          project.task_count === 1 ? 'task' : 'tasks'
        } will become standalone tasks. Nothing else is deleted.`}
        confirmLabel="Delete project"
        onCancel={() => setDeleteOpen(false)}
        onConfirm={handleDeleteProject}
      />

      <ConfirmDialog
        open={deletingTask !== null}
        title="Delete task"
        message={
          deletingTask
            ? `Delete "${deletingTask.title}"? This cannot be undone.`
            : ''
        }
        confirmLabel="Delete task"
        onCancel={() => setDeletingTask(null)}
        onConfirm={handleDeleteTask}
      />
    </div>
  )
}
