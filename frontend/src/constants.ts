import type {
  Priority,
  ProjectStatus,
  TaskStatus,
} from './types/models'

export const PROJECT_STATUSES: ProjectStatus[] = [
  'Planned',
  'Active',
  'On Hold',
  'Completed',
  'Archived',
]

export const TASK_STATUSES: TaskStatus[] = [
  'Todo',
  'In Progress',
  'Completed',
]

export const PRIORITIES: Priority[] = ['Low', 'Medium', 'High']
