import type { Project, Task } from '../types/models'

export function makeProject(overrides: Partial<Project> = {}): Project {
  return {
    id: 1,
    title: 'Website refresh',
    description: null,
    status: 'Active',
    priority: 'High',
    start_date: null,
    target_date: null,
    task_count: 0,
    completed_task_count: 0,
    created_at: '2026-12-01T09:00:00Z',
    updated_at: '2026-12-01T09:00:00Z',
    ...overrides,
  }
}

export function makeTask(overrides: Partial<Task> = {}): Task {
  return {
    id: 1,
    title: 'Fix the hero layout',
    description: null,
    status: 'Todo',
    priority: 'Medium',
    project_id: null,
    due_date: null,
    estimated_minutes: null,
    completed_at: null,
    created_at: '2026-12-01T09:00:00Z',
    updated_at: '2026-12-01T09:00:00Z',
    ...overrides,
  }
}
