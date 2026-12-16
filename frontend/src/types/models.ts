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
}

export interface CommitmentSettingsUpdate {
  active_project_limit?: number
  daily_capacity_minutes?: number
  momentum_enabled?: boolean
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
