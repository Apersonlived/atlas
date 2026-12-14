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

export interface Task {
  id: number
  title: string
  description: string | null
  status: TaskStatus
  priority: Priority
  project_id: number | null
  due_date: string | null
  estimated_minutes: number | null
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
}

export interface TaskUpdateInput {
  title?: string
  description?: string | null
  status?: TaskStatus
  priority?: Priority
  due_date?: string | null
  estimated_minutes?: number | null
  project_id?: number | null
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
