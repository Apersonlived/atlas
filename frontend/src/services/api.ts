import type {
  Account,
  CalendarFeedStatus,
  CalendarUpcoming,
  CarryForwardItem,
  CommitmentSettings,
  CommitmentSettingsUpdate,
  DeleteAccountInput,
  ExportEntity,
  FocusInterruption,
  FocusInterruptionInput,
  FocusSession,
  FocusSessionStartInput,
  FocusSessionStatus,
  Idea,
  IdeaCreateInput,
  IdeaStatus,
  LoginInput,
  Momentum,
  NotificationLogEntry,
  NotificationSettings,
  NotificationSettingsUpdate,
  NotificationTestResult,
  Overview,
  Plan,
  PlanSummary,
  PlanUpsertInput,
  Project,
  ProjectCreateInput,
  ProjectFilters,
  ProjectGuard,
  ProjectUpdateInput,
  PromoteIdeaInput,
  Reflection,
  ReflectionInput,
  RegisterInput,
  Task,
  TaskCreateInput,
  TaskFilters,
  TaskUpdateInput,
  WeeklySummary,
} from '../types/models'

const API_URL = (import.meta.env.VITE_API_URL ?? '/api').replace(/\/$/, '')

type QueryValue = string | number | boolean | undefined

export class ApiError extends Error {
  readonly status: number
  readonly detail: string
  readonly activeSession: FocusSession | null

  constructor(
    status: number,
    detail: string,
    activeSession: FocusSession | null = null,
  ) {
    super(detail)
    this.name = 'ApiError'
    this.status = status
    this.detail = detail
    this.activeSession = activeSession
  }
}

function queryString(values: Record<string, QueryValue>): string {
  const search = new URLSearchParams()
  for (const [key, value] of Object.entries(values)) {
    if (value !== undefined) {
      search.set(key, String(value))
    }
  }
  const query = search.toString()
  return query ? `?${query}` : ''
}

interface ErrorBody {
  detail: string
  activeSession: FocusSession | null
}

async function parseError(response: Response): Promise<ErrorBody> {
  try {
    const body: unknown = await response.json()
    if (typeof body === 'object' && body !== null && 'detail' in body) {
      const detail = (body as { detail: unknown }).detail
      const active =
        'active_session' in body
          ? (body as { active_session?: unknown }).active_session
          : null
      const activeSession =
        typeof active === 'object' && active !== null
          ? (active as FocusSession)
          : null
      if (typeof detail === 'string') {
        return { detail, activeSession }
      }
      if (Array.isArray(detail)) {
        return {
          detail: 'Please check the highlighted fields.',
          activeSession,
        }
      }
    }
  } catch {
    // A non-JSON error body falls back to the status message.
  }
  return {
    detail: `That request failed (${response.status}). Try again.`,
    activeSession: null,
  }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers)
  if (init.body !== undefined) {
    headers.set('Content-Type', 'application/json')
  }

  const response = await fetch(`${API_URL}${path}`, {
    ...init,
    headers,
    credentials: 'include',
  })

  if (!response.ok) {
    if (response.status === 401 && typeof window !== 'undefined') {
      window.dispatchEvent(new Event('atlas:unauthorized'))
    }
    const parsed = await parseError(response)
    throw new ApiError(response.status, parsed.detail, parsed.activeSession)
  }

  if (response.status === 204) {
    return undefined as T
  }

  return (await response.json()) as T
}

export function errorMessage(error: unknown): string {
  if (error instanceof ApiError) {
    return error.detail
  }
  if (error instanceof TypeError) {
    return 'Could not reach the server. Check that ATLAS is running.'
  }
  if (error instanceof Error) {
    return error.message
  }
  return 'Something went wrong. Try again.'
}

export const api = {
  register(payload: RegisterInput): Promise<Account> {
    return request<Account>('/auth/register', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },

  login(payload: LoginInput): Promise<Account> {
    return request<Account>('/auth/login', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },

  logout(): Promise<void> {
    return request<void>('/auth/logout', { method: 'POST' })
  },

  getAccount(): Promise<Account> {
    return request<Account>('/auth/me')
  },

  listIdeas(status?: IdeaStatus): Promise<Idea[]> {
    return request<Idea[]>(`/ideas${queryString({ status })}`)
  },

  createIdea(payload: IdeaCreateInput): Promise<Idea> {
    return request<Idea>('/ideas', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },

  promoteIdea(ideaId: number, payload: PromoteIdeaInput): Promise<Idea> {
    return request<Idea>(`/ideas/${ideaId}/promote`, {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },

  discardIdea(ideaId: number): Promise<Idea> {
    return request<Idea>(`/ideas/${ideaId}/discard`, { method: 'POST' })
  },

  deleteIdea(ideaId: number): Promise<void> {
    return request<void>(`/ideas/${ideaId}`, { method: 'DELETE' })
  },

  exportJsonUrl(): string {
    return `${API_URL}/export/json`
  },

  exportCsvUrl(entity: ExportEntity): string {
    return `${API_URL}/export/csv/${entity}`
  },

  deleteAccount(payload: DeleteAccountInput): Promise<void> {
    return request<void>('/auth/account', {
      method: 'DELETE',
      body: JSON.stringify(payload),
    })
  },

  listProjects(filters: ProjectFilters = {}): Promise<Project[]> {
    return request<Project[]>(
      `/projects${queryString({
        status: filters.status,
        priority: filters.priority,
        sort: filters.sort,
      })}`,
    )
  },

  getProject(projectId: number): Promise<Project> {
    return request<Project>(`/projects/${projectId}`)
  },

  createProject(payload: ProjectCreateInput): Promise<Project> {
    return request<Project>('/projects', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },

  updateProject(
    projectId: number,
    payload: ProjectUpdateInput,
  ): Promise<Project> {
    return request<Project>(`/projects/${projectId}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    })
  },

  deleteProject(projectId: number): Promise<void> {
    return request<void>(`/projects/${projectId}`, { method: 'DELETE' })
  },

  listProjectTasks(
    projectId: number,
    filters: Pick<TaskFilters, 'status' | 'priority' | 'sort'> = {},
  ): Promise<Task[]> {
    return request<Task[]>(
      `/projects/${projectId}/tasks${queryString({
        status: filters.status,
        priority: filters.priority,
        sort: filters.sort,
      })}`,
    )
  },

  listTasks(filters: TaskFilters = {}): Promise<Task[]> {
    return request<Task[]>(
      `/tasks${queryString({
        status: filters.status,
        priority: filters.priority,
        project_id: filters.project_id,
        standalone: filters.standalone,
        sort: filters.sort,
      })}`,
    )
  },

  getTask(taskId: number): Promise<Task> {
    return request<Task>(`/tasks/${taskId}`)
  },

  createTask(payload: TaskCreateInput): Promise<Task> {
    return request<Task>('/tasks', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },

  updateTask(taskId: number, payload: TaskUpdateInput): Promise<Task> {
    return request<Task>(`/tasks/${taskId}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    })
  },

  deleteTask(taskId: number): Promise<void> {
    return request<void>(`/tasks/${taskId}`, { method: 'DELETE' })
  },

  getPlan(planDate: string): Promise<Plan> {
    return request<Plan>(`/plans/${planDate}`)
  },

  getPlanSummary(planDate: string): Promise<PlanSummary> {
    return request<PlanSummary>(`/plans/${planDate}/summary`)
  },

  savePlan(planDate: string, payload: PlanUpsertInput): Promise<Plan> {
    return request<Plan>(`/plans/${planDate}`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    })
  },

  listPlans(
    filters: { from_date?: string; to_date?: string; limit?: number } = {},
  ): Promise<PlanSummary[]> {
    return request<PlanSummary[]>(
      `/plans${queryString({
        from_date: filters.from_date,
        to_date: filters.to_date,
        limit: filters.limit,
      })}`,
    )
  },

  getCarryForward(
    planDate: string,
    fromDate?: string,
  ): Promise<CarryForwardItem[]> {
    return request<CarryForwardItem[]>(
      `/plans/${planDate}/carry-forward${queryString({
        from_date: fromDate,
      })}`,
    )
  },

  carryForward(planDate: string, fromDate?: string): Promise<Plan> {
    return request<Plan>(
      `/plans/${planDate}/carry-forward${queryString({
        from_date: fromDate,
      })}`,
      { method: 'POST' },
    )
  },

  getMomentum(days = 14): Promise<Momentum> {
    return request<Momentum>(`/momentum${queryString({ days })}`)
  },

  getOverview(periodDays = 7): Promise<Overview> {
    return request<Overview>(
      `/overview${queryString({ period_days: periodDays })}`,
    )
  },

  getProjectGuard(): Promise<ProjectGuard> {
    return request<ProjectGuard>('/projects/guard')
  },

  getCommitmentSettings(): Promise<CommitmentSettings> {
    return request<CommitmentSettings>('/settings/commitment')
  },

  updateCommitmentSettings(
    payload: CommitmentSettingsUpdate,
  ): Promise<CommitmentSettings> {
    return request<CommitmentSettings>('/settings/commitment', {
      method: 'PATCH',
      body: JSON.stringify(payload),
    })
  },

  getActiveFocusSession(): Promise<FocusSession | null> {
    return request<FocusSession | null>('/focus-sessions/active')
  },

  listFocusSessions(
    filters: {
      status?: FocusSessionStatus
      task_id?: number
      limit?: number
    } = {},
  ): Promise<FocusSession[]> {
    return request<FocusSession[]>(
      `/focus-sessions${queryString({
        status: filters.status,
        task_id: filters.task_id,
        limit: filters.limit,
      })}`,
    )
  },

  getFocusSession(sessionId: number): Promise<FocusSession> {
    return request<FocusSession>(`/focus-sessions/${sessionId}`)
  },

  startFocusSession(payload: FocusSessionStartInput): Promise<FocusSession> {
    return request<FocusSession>('/focus-sessions', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },

  pauseFocusSession(sessionId: number): Promise<FocusSession> {
    return request<FocusSession>(`/focus-sessions/${sessionId}/pause`, {
      method: 'POST',
    })
  },

  resumeFocusSession(sessionId: number): Promise<FocusSession> {
    return request<FocusSession>(`/focus-sessions/${sessionId}/resume`, {
      method: 'POST',
    })
  },

  finishFocusSession(sessionId: number, note?: string): Promise<FocusSession> {
    return request<FocusSession>(`/focus-sessions/${sessionId}/finish`, {
      method: 'POST',
      body: JSON.stringify({ note: note?.trim() || null }),
    })
  },

  abandonFocusSession(
    sessionId: number,
    note?: string,
  ): Promise<FocusSession> {
    return request<FocusSession>(`/focus-sessions/${sessionId}/abandon`, {
      method: 'POST',
      body: JSON.stringify({ note: note?.trim() || null }),
    })
  },

  recordFocusInterruption(
    sessionId: number,
    payload: FocusInterruptionInput,
  ): Promise<FocusInterruption> {
    return request<FocusInterruption>(
      `/focus-sessions/${sessionId}/interruptions`,
      {
        method: 'POST',
        body: JSON.stringify(payload),
      },
    )
  },

  listFocusInterruptions(sessionId: number): Promise<FocusInterruption[]> {
    return request<FocusInterruption[]>(
      `/focus-sessions/${sessionId}/interruptions`,
    )
  },

  listReflections(
    filters: { from_date?: string; to_date?: string; limit?: number } = {},
  ): Promise<Reflection[]> {
    return request<Reflection[]>(
      `/reflections${queryString({
        from_date: filters.from_date,
        to_date: filters.to_date,
        limit: filters.limit,
      })}`,
    )
  },

  getReflection(reflectionDate: string): Promise<Reflection> {
    return request<Reflection>(`/reflections/${reflectionDate}`)
  },

  saveReflection(
    reflectionDate: string,
    payload: ReflectionInput,
  ): Promise<Reflection> {
    return request<Reflection>(`/reflections/${reflectionDate}`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    })
  },

  deleteReflection(reflectionDate: string): Promise<void> {
    return request<void>(`/reflections/${reflectionDate}`, {
      method: 'DELETE',
    })
  },

  getWeeklySummary(weekStart?: string): Promise<WeeklySummary> {
    return request<WeeklySummary>(
      `/reflections/weekly${queryString({ week_start: weekStart })}`,
    )
  },

  getCalendarUpcoming(
    filters: {
      days?: number
      include_due?: boolean
      include_planned?: boolean
    } = {},
  ): Promise<CalendarUpcoming> {
    return request<CalendarUpcoming>(
      `/calendar/upcoming${queryString({
        days: filters.days,
        include_due: filters.include_due,
        include_planned: filters.include_planned,
      })}`,
    )
  },

  calendarExportUrl(
    filters: { include_due?: boolean; include_planned?: boolean } = {},
  ): string {
    return `${API_URL}/calendar/export.ics${queryString({
      include_due: filters.include_due,
      include_planned: filters.include_planned,
    })}`
  },

  getCalendarFeed(): Promise<CalendarFeedStatus> {
    return request<CalendarFeedStatus>('/calendar/feed')
  },

  createCalendarFeed(): Promise<CalendarFeedStatus> {
    return request<CalendarFeedStatus>('/calendar/feed', { method: 'POST' })
  },

  rotateCalendarFeed(): Promise<CalendarFeedStatus> {
    return request<CalendarFeedStatus>('/calendar/feed/rotate', {
      method: 'POST',
    })
  },

  revokeCalendarFeed(): Promise<void> {
    return request<void>('/calendar/feed', { method: 'DELETE' })
  },

  getNotificationSettings(): Promise<NotificationSettings> {
    return request<NotificationSettings>('/settings/notifications')
  },

  updateNotificationSettings(
    payload: NotificationSettingsUpdate,
  ): Promise<NotificationSettings> {
    return request<NotificationSettings>('/settings/notifications', {
      method: 'PATCH',
      body: JSON.stringify(payload),
    })
  },

  listNotificationLog(limit?: number): Promise<NotificationLogEntry[]> {
    return request<NotificationLogEntry[]>(
      `/notifications/log${queryString({ limit })}`,
    )
  },

  sendTestNotification(): Promise<NotificationTestResult> {
    return request<NotificationTestResult>('/notifications/test', {
      method: 'POST',
    })
  },
}
