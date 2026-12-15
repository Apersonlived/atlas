import { useCallback, useMemo, useState } from 'react'
import type { FormEvent } from 'react'
import { ConfirmDialog } from '../components/ConfirmDialog'
import { EmptyState } from '../components/EmptyState'
import { ErrorBanner } from '../components/ErrorBanner'
import { LoadingRows } from '../components/LoadingRows'
import { Modal } from '../components/Modal'
import { PlusIcon } from '../components/Icons'
import { PageHeader } from '../components/PageHeader'
import { TaskForm } from '../components/TaskForm'
import { TaskRow } from '../components/TaskRow'
import { PRIORITIES, TASK_STATUSES } from '../constants'
import { useApiData } from '../hooks/useApiData'
import { api, errorMessage } from '../services/api'
import type {
  Priority,
  Project,
  Task,
  TaskSort,
  TaskStatus,
} from '../types/models'
import { addDays, daysFromToday, localDateString } from '../utils/format'

type Urgency = 'All' | 'Overdue' | 'Today' | 'Next 7 days' | 'No date' | 'Completed'
type StatusFilter = TaskStatus | 'All'
type PriorityFilter = Priority | 'All'
type ProjectFilter = number | 'All' | 'Standalone'

const URGENCIES: Urgency[] = [
  'All',
  'Overdue',
  'Today',
  'Next 7 days',
  'No date',
  'Completed',
]

interface TasksData {
  tasks: Task[]
  projects: Project[]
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

export function TasksPage() {
  const load = useCallback(async (): Promise<TasksData> => {
    const [tasks, projects] = await Promise.all([
      api.listTasks({ sort: 'due_date' }),
      api.listProjects(),
    ])
    return { tasks, projects }
  }, [])

  const { data, loading, error, reload } = useApiData(load)
  const [urgency, setUrgency] = useState<Urgency>('All')
  const [statusFilter, setStatusFilter] = useState<StatusFilter>('All')
  const [priorityFilter, setPriorityFilter] = useState<PriorityFilter>('All')
  const [projectFilter, setProjectFilter] = useState<ProjectFilter>('All')
  const [sort, setSort] = useState<TaskSort>('due_date')
  const [search, setSearch] = useState('')

  const [newOpen, setNewOpen] = useState(false)
  const [newParent, setNewParent] = useState<Task | null>(null)
  const [editing, setEditing] = useState<Task | null>(null)
  const [deleting, setDeleting] = useState<Task | null>(null)
  const [quickTitle, setQuickTitle] = useState('')
  const [quickPending, setQuickPending] = useState(false)
  const [actionError, setActionError] = useState<string | null>(null)
  const [showCompleted, setShowCompleted] = useState(false)

  const tasks = data?.tasks ?? []
  const projects = useMemo(() => data?.projects ?? [], [data])
  const projectNames = useMemo(
    () => new Map(projects.map((project) => [project.id, project.title])),
    [projects],
  )

  const filtered = tasks.filter((task) => {
    const query = search.trim().toLowerCase()
    if (query && !task.title.toLowerCase().includes(query)) {
      return false
    }
    if (statusFilter !== 'All' && task.status !== statusFilter) {
      return false
    }
    if (priorityFilter !== 'All' && task.priority !== priorityFilter) {
      return false
    }
    if (projectFilter === 'Standalone' && task.project_id !== null) {
      return false
    }
    if (
      typeof projectFilter === 'number' &&
      task.project_id !== projectFilter
    ) {
      return false
    }

    if (urgency === 'Completed') {
      return task.status === 'Completed'
    }
    if (urgency === 'All') {
      return true
    }
    if (task.status === 'Completed') {
      return false
    }
    if (urgency === 'No date') {
      return task.due_date === null
    }
    if (task.due_date === null) {
      return false
    }
    const days = daysFromToday(task.due_date)
    if (urgency === 'Overdue') {
      return days < 0
    }
    if (urgency === 'Today') {
      return days === 0
    }
    return days > 0 && days <= 7
  })

  const sorted = [...filtered].sort((a, b) => {
    if (sort === 'priority') {
      const rank: Record<Priority, number> = { High: 0, Medium: 1, Low: 2 }
      return rank[a.priority] - rank[b.priority] || a.title.localeCompare(b.title)
    }
    if (sort === 'created') {
      return b.created_at.localeCompare(a.created_at)
    }
    if (a.due_date === null && b.due_date === null) {
      return a.title.localeCompare(b.title)
    }
    if (a.due_date === null) {
      return 1
    }
    if (b.due_date === null) {
      return -1
    }
    return a.due_date.localeCompare(b.due_date)
  })

  const arranged = arrangeWithChildren(sorted)

  const openGroups = useMemo(() => {
    const today = localDateString()
    const overdue: Task[] = []
    const dueToday: Task[] = []
    const nextDays: Task[] = []
    const later: Task[] = []
    const noDate: Task[] = []

    for (const task of arranged) {
      if (task.status === 'Completed') {
        continue
      }
      if (task.due_date === null) {
        noDate.push(task)
        continue
      }
      if (task.due_date < today) {
        overdue.push(task)
      } else if (task.due_date === today) {
        dueToday.push(task)
      } else if (task.due_date <= addDays(today, 7)) {
        nextDays.push(task)
      } else {
        later.push(task)
      }
    }

    return [
      { label: 'Overdue', tasks: overdue },
      { label: 'Today', tasks: dueToday },
      { label: 'Next 7 days', tasks: nextDays },
      { label: 'Later', tasks: later },
      { label: 'No date', tasks: noDate },
    ].filter((group) => group.tasks.length > 0)
  }, [arranged])

  const completed = arranged.filter((task) => task.status === 'Completed')
  const hasFilters =
    urgency !== 'All' ||
    statusFilter !== 'All' ||
    priorityFilter !== 'All' ||
    projectFilter !== 'All' ||
    search.trim() !== ''

  async function handleQuickAdd(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const title = quickTitle.trim()
    if (!title) {
      return
    }

    setQuickPending(true)
    setActionError(null)
    try {
      await api.createTask({
        title,
        project_id:
          typeof projectFilter === 'number' ? projectFilter : undefined,
      })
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

  async function handleDelete() {
    if (!deleting) {
      return
    }
    await api.deleteTask(deleting.id)
    setDeleting(null)
    reload()
  }

  function clearFilters() {
    setUrgency('All')
    setStatusFilter('All')
    setPriorityFilter('All')
    setProjectFilter('All')
    setSearch('')
  }

  function openNewTask(parent: Task | null = null) {
    setNewParent(parent)
    setNewOpen(true)
  }

  const totalOpen = tasks.filter((task) => task.status !== 'Completed').length

  return (
    <div className="page">
      <PageHeader title="Tasks" count={tasks.length}>
        <button
          type="button"
          className="btn btn--primary"
          onClick={() => openNewTask()}
        >
          <PlusIcon size={18} />
          New task
        </button>
      </PageHeader>

      <form className="quick-add" onSubmit={handleQuickAdd}>
        <label className="sr-only" htmlFor="tasks-quick-add">
          Add a task
        </label>
        <input
          id="tasks-quick-add"
          value={quickTitle}
          onChange={(event) => setQuickTitle(event.target.value)}
          placeholder="Add a task…"
          maxLength={200}
          autoComplete="off"
        />
        <button
          type="submit"
          className="btn btn--primary"
          disabled={quickPending || quickTitle.trim() === ''}
        >
          {quickPending ? 'Adding…' : 'Add'}
        </button>
      </form>

      <div className="toolbar">
        <input
          type="search"
          className="search"
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          placeholder="Search tasks"
          aria-label="Search tasks"
        />
        <div className="chips" role="group" aria-label="Filter by urgency">
          {URGENCIES.map((value) => (
            <button
              key={value}
              type="button"
              className={urgency === value ? 'chip chip--active' : 'chip'}
              aria-pressed={urgency === value}
              onClick={() => setUrgency(value)}
            >
              {value}
            </button>
          ))}
        </div>
      </div>

      <div className="toolbar toolbar--secondary">
        <div className="toolbar__selects">
          <label className="select-label">
            <span>Status</span>
            <select
              value={statusFilter}
              onChange={(event) =>
                setStatusFilter(event.target.value as StatusFilter)
              }
            >
              <option value="All">All</option>
              {TASK_STATUSES.map((value) => (
                <option key={value} value={value}>
                  {value}
                </option>
              ))}
            </select>
          </label>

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
            <span>Project</span>
            <select
              value={projectFilter === 'All' ? 'All' : String(projectFilter)}
              onChange={(event) => {
                const value = event.target.value
                setProjectFilter(
                  value === 'All' || value === 'Standalone'
                    ? value
                    : Number(value),
                )
              }}
            >
              <option value="All">All</option>
              <option value="Standalone">No project</option>
              {projects.map((project) => (
                <option key={project.id} value={project.id}>
                  {project.title}
                </option>
              ))}
            </select>
          </label>

          <label className="select-label">
            <span>Sort</span>
            <select
              value={sort}
              onChange={(event) => setSort(event.target.value as TaskSort)}
            >
              <option value="due_date">Due date</option>
              <option value="priority">Priority</option>
              <option value="created">Created</option>
            </select>
          </label>
        </div>

        {hasFilters ? (
          <button
            type="button"
            className="btn btn--ghost btn--small"
            onClick={clearFilters}
          >
            Clear filters
          </button>
        ) : null}
      </div>

      {actionError ? <ErrorBanner message={actionError} /> : null}
      {error ? <ErrorBanner message={error} onRetry={reload} /> : null}

      {loading && !data ? (
        <LoadingRows rows={6} />
      ) : tasks.length === 0 ? (
        <EmptyState
          title="Nothing waiting. Add a task when something comes up."
          action={
            <button
              type="button"
              className="btn btn--ghost"
              onClick={() => openNewTask()}
            >
              New task
            </button>
          }
        />
      ) : sorted.length === 0 && urgency !== 'Completed' ? (
        <EmptyState
          title={
            search.trim() !== ''
              ? `No matches for "${search.trim()}". Try a shorter word.`
              : 'No tasks match these filters.'
          }
          action={
            hasFilters ? (
              <button
                type="button"
                className="btn btn--ghost"
                onClick={clearFilters}
              >
                Clear filters
              </button>
            ) : undefined
          }
        />
      ) : (
        <>
          {openGroups.map((group) => (
            <section className="section" key={group.label}>
              <div className="section__header">
                <h2>{group.label}</h2>
                <span className="section__count">{group.tasks.length}</span>
              </div>
              <div className="list">
                {group.tasks.map((task) => (
                  <TaskRow
                    key={task.id}
                    task={task}
                    projectName={
                      task.project_id !== null
                        ? projectNames.get(task.project_id)
                        : null
                    }
                    onToggle={handleToggle}
                    onEdit={setEditing}
                    onDelete={setDeleting}
                    onAddSubtask={openNewTask}
                  />
                ))}
              </div>
            </section>
          ))}

          {completed.length > 0 ? (
            <div className="completed-group">
              <button
                type="button"
                className="completed-group__toggle"
                aria-expanded={showCompleted || urgency === 'Completed'}
                onClick={() => setShowCompleted((current) => !current)}
              >
                Completed ({completed.length})
                <span className="completed-group__chevron" aria-hidden="true">
                  {showCompleted || urgency === 'Completed' ? '⌃' : '⌄'}
                </span>
              </button>
              {showCompleted || urgency === 'Completed' ? (
                <div className="list">
                  {completed.map((task) => (
                    <TaskRow
                      key={task.id}
                      task={task}
                      projectName={
                        task.project_id !== null
                          ? projectNames.get(task.project_id)
                          : null
                      }
                      onToggle={handleToggle}
                      onEdit={setEditing}
                      onDelete={setDeleting}
                      onAddSubtask={openNewTask}
                    />
                  ))}
                </div>
              ) : null}
            </div>
          ) : null}

          {totalOpen === 0 ? (
            <p className="quiet quiet--footnote">
              Everything is complete. Enjoy the quiet.
            </p>
          ) : null}
        </>
      )}

      <Modal
        open={newOpen}
        title={newParent ? 'New subtask' : 'New task'}
        onClose={() => {
          setNewOpen(false)
          setNewParent(null)
        }}
      >
        {newOpen ? (
          <TaskForm
            projects={projects}
            tasks={tasks}
            defaultProjectId={
              newParent?.project_id === null
                ? undefined
                : newParent?.project_id
            }
            defaultParentTaskId={newParent?.id}
            onSaved={() => {
              setNewOpen(false)
              setNewParent(null)
              reload()
            }}
            onCancel={() => {
              setNewOpen(false)
              setNewParent(null)
            }}
          />
        ) : null}
      </Modal>

      <Modal
        open={editing !== null}
        title="Edit task"
        onClose={() => setEditing(null)}
      >
        {editing ? (
          <TaskForm
            task={editing}
            projects={projects}
            tasks={tasks}
            onSaved={() => {
              setEditing(null)
              reload()
            }}
            onCancel={() => setEditing(null)}
          />
        ) : null}
      </Modal>

      <ConfirmDialog
        open={deleting !== null}
        title="Delete task"
        message={
          deleting
            ? `Delete "${deleting.title}"? This cannot be undone.`
            : ''
        }
        confirmLabel="Delete task"
        onCancel={() => setDeleting(null)}
        onConfirm={handleDelete}
      />
    </div>
  )
}
