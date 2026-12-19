export type ProjectStatus =
  | 'Planned'
  | 'Active'
  | 'On Hold'
  | 'Completed'
  | 'Archived'

export type TaskStatus = 'Todo' | 'In Progress' | 'Completed'

export type Priority = 'Low' | 'Medium' | 'High'

export type ProjectSort = 'recent' | 'target_date' | 'priority'

export type TaskSort = 'created' | 'due_date' | 'priority'

export type DailyOutcomeState =
  | 'kept'
  | 'rest'
  | 'freeze'
  | 'missed'
  | 'neutral'

export interface Project {
  id: number
  title: string
  description: string | null
  status: ProjectStatus
  priority: Priority
  start_date: string | null
  target_date: string | null
  task_count: number
  completed_task_count: number
  created_at: string
  updated_at: string
}

export interface ProjectCreateInput {
  title: string
  description?: string | null
  status?: ProjectStatus
  priority?: Priority
  start_date?: string | null
  target_date?: string | null
}

export interface ProjectUpdateInput {
  title?: string
  description?: string | null
  status?: ProjectStatus
  priority?: Priority
  start_date?: string | null
  target_date?: string | null
}

export interface GuardProject {
  id: number
  title: string
}

export interface ProjectGuard {
  active_count: number
  limit: number
  at_limit: boolean
  active_projects: GuardProject[]
}

export interface Task {
  id: number
  title: string
  description: string | null
  status: TaskStatus
  priority: Priority
  project_id: number | null
  parent_task_id: number | null
  due_date: string | null
  estimated_minutes: number | null
  effective_estimated_minutes: number | null
  subtask_count: number
  completed_subtask_count: number
  completed_at: string | null
  reminder_enabled: boolean
  reminder_at: string | null
  created_at: string
  updated_at: string
}

export interface TaskCreateInput {
  title: string
  description?: string | null
  status?: TaskStatus
  priority?: Priority
  due_date?: string | null
  estimated_minutes?: number | null
  project_id?: number | null
  parent_task_id?: number | null
  reminder_enabled?: boolean
  reminder_at?: string | null
}

export interface TaskUpdateInput {
  title?: string
  description?: string | null
  status?: TaskStatus
  priority?: Priority
  due_date?: string | null
  estimated_minutes?: number | null
  project_id?: number | null
  parent_task_id?: number | null
  reminder_enabled?: boolean
  reminder_at?: string | null
}

export interface ProjectFilters {
  status?: ProjectStatus
  priority?: Priority
  sort?: ProjectSort
}

export interface TaskFilters {
  status?: TaskStatus
  priority?: Priority
  project_id?: number
  standalone?: boolean
  sort?: TaskSort
}

export interface PlanItem {
  id: number
  task_id: number | null
  task_title: string
  planned_minutes: number | null
  is_mit: boolean
  sort_order: number
  task_status: TaskStatus | null
  project_id: number | null
  project_title: string | null
}

export interface Plan {
  id: number
  plan_date: string
  is_rest_day: boolean
  items: PlanItem[]
  mit_item_id: number | null
  task_count: number
  planned_minutes: number
  capacity_minutes: number
  over_capacity: boolean
  read_only: boolean
  created_at: string
  updated_at: string
}

export interface PlanItemInput {
  task_id: number
  planned_minutes?: number | null
  is_mit?: boolean
}

export interface PlanUpsertInput {
  items: PlanItemInput[]
  is_rest_day?: boolean
}

export interface PlanSummary {
  plan_date: string
  is_rest_day: boolean
  task_count: number
  planned_minutes: number
  mit_title: string | null
  mit_completed: boolean
  outcome_state: DailyOutcomeState | null
}

export interface CarryForwardItem {
  task_id: number
  task_title: string
  planned_minutes: number | null
  source_date: string
}

export interface MomentumDay {
  day: string
  state: string
}

export interface Momentum {
  enabled: boolean
  streak: number
  freeze_bank: number
  today_state: string
  days: MomentumDay[]
}

export interface OverviewStats {
  mits_kept: number
  mits_planned: number
  tasks_completed: number
  focus_minutes: number
  plan_follow_through: number
}

export interface FocusByProject {
  project_id: number
  project_title: string
  minutes: number
}

export interface Overview {
  period_days: number
  stats: OverviewStats
  momentum: Momentum
  recent_plans: PlanSummary[]
  focus_by_project: FocusByProject[]
}

export interface CommitmentSettings {
  active_project_limit: number
  daily_capacity_minutes: number
  momentum_enabled: boolean
  timezone: string
  week_start: number
}

export interface CommitmentSettingsUpdate {
  active_project_limit?: number
  daily_capacity_minutes?: number
  momentum_enabled?: boolean
  timezone?: string
  week_start?: number
}

export type IdeaStatus = 'parked' | 'promoted' | 'discarded'

export interface Idea {
  id: number
  title: string
  note: string | null
  status: IdeaStatus
  project_id: number | null
  created_at: string
  updated_at: string
}

export interface IdeaCreateInput {
  title: string
  note?: string | null
}

export interface PromoteIdeaInput {
  status?: ProjectStatus
  priority?: Priority
}

export interface DeleteAccountInput {
  email: string
  password: string
}

export type ExportEntity =
  | 'projects'
  | 'tasks'
  | 'ideas'
  | 'daily-plans'
  | 'daily-plan-items'
  | 'daily-outcomes'
  | 'focus-sessions'
  | 'focus-interruptions'
  | 'reflections'
  | 'notification-logs'

export type NotificationChannel = 'ntfy' | 'telegram'

export type NotificationEventType =
  | 'missing_plan'
  | 'mit_not_started'
  | 'due_today'
  | 'close_out'
  | 'task_reminder'
  | 'test'

export type NotificationStatus = 'sent' | 'skipped' | 'failed'

export interface NotificationSettings {
  enabled: boolean
  channel: NotificationChannel
  destination: string | null
  quiet_hours_enabled: boolean
  quiet_start: string
  quiet_end: string
  daily_cap: number
  missing_plan_time: string
  mit_not_started_time: string
  due_today_time: string
  close_out_time: string
}

export interface NotificationSettingsUpdate {
  enabled?: boolean
  channel?: NotificationChannel
  destination?: string | null
  quiet_hours_enabled?: boolean
  quiet_start?: string
  quiet_end?: string
  daily_cap?: number
  missing_plan_time?: string
  mit_not_started_time?: string
  due_today_time?: string
  close_out_time?: string
}

export interface NotificationLogEntry {
  id: number
  event_type: NotificationEventType
  event_key: string
  event_date: string
  status: NotificationStatus
  detail: string | null
  created_at: string
}

export interface NotificationTestResult {
  status: NotificationStatus
  detail: string
}

export interface CalendarFeedStatus {
  active: boolean
  url: string | null
  token_created_at: string | null
}

export interface CalendarUpcomingEvent {
  kind: 'due' | 'plan'
  title: string
  lines: string[]
}

export interface CalendarUpcomingDay {
  date: string
  events: CalendarUpcomingEvent[]
}

export interface CalendarUpcoming {
  from_date: string
  to_date: string
  days: CalendarUpcomingDay[]
}

export type FocusSessionStatus = 'active' | 'paused' | 'completed' | 'abandoned'

export type FocusInterruptionCategory =
  | 'internal'
  | 'external'
  | 'break'
  | 'other'

export interface FocusInterruption {
  id: number
  session_id: number
  category: FocusInterruptionCategory
  note: string | null
  created_at: string
  updated_at: string
}

export interface FocusSession {
  id: number
  task_id: number | null
  task_title: string
  planned_minutes: number | null
  status: FocusSessionStatus
  started_at: string
  ended_at: string | null
  paused_at: string | null
  paused_seconds: number
  actual_seconds: number | null
  closing_note: string | null
  elapsed_seconds: number
  remaining_seconds: number | null
  overtime_seconds: number | null
  interruptions: FocusInterruption[]
  created_at: string
  updated_at: string
}

export interface FocusSessionStartInput {
  task_id: number
  planned_minutes?: number | null
}

export interface FocusInterruptionInput {
  category: FocusInterruptionCategory
  note?: string | null
}

export interface Reflection {
  id: number
  reflection_date: string
  completed_work: string | null
  blockers: string | null
  distractions: string | null
  notes: string | null
  created_at: string
  updated_at: string
}

export interface ReflectionInput {
  completed_work?: string | null
  blockers?: string | null
  distractions?: string | null
  notes?: string | null
}

export interface InterruptionBreakdown {
  internal: number
  external: number
  break: number
  other: number
}

export interface WeeklyFocusSummary {
  completed_sessions: number
  abandoned_sessions: number
  planned_minutes: number
  actual_minutes: number
  interruptions_total: number
  interruptions_by_category: InterruptionBreakdown
}

export interface WeeklyTaskSummary {
  tasks_completed: number
  days_planned: number
  rest_days: number
  planned_items: number
  unfinished_items: number
  mits_planned: number
  mits_kept: number
}

export interface TaskTimeSummary {
  task_id: number | null
  task_title: string
  session_count: number
  planned_minutes: number
  actual_minutes: number
  interruption_count: number
}

export interface RecurringItem {
  text: string
  count: number
}

export interface RecurringObstacles {
  blockers: RecurringItem[]
  distractions: RecurringItem[]
}

export interface WeeklySummary {
  week_start: string
  week_end: string
  focus: WeeklyFocusSummary
  tasks: WeeklyTaskSummary
  reflections_count: number
  recurring_obstacles: RecurringObstacles
  task_time: TaskTimeSummary[]
  insights: string[]
}

export interface Account {
  id: number
  email: string
  created_at: string
}

export interface LoginInput {
  email: string
  password: string
}

export interface RegisterInput {
  email: string
  password: string
  invite_code?: string
}
