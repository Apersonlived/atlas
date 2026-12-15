import type { Plan, PlanItem, Project, Task } from '../types/models'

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
    parent_task_id: null,
    due_date: null,
    estimated_minutes: null,
    effective_estimated_minutes: null,
    subtask_count: 0,
    completed_subtask_count: 0,
    completed_at: null,
    created_at: '2026-12-01T09:00:00Z',
    updated_at: '2026-12-01T09:00:00Z',
    ...overrides,
  }
}

export function makePlanItem(overrides: Partial<PlanItem> = {}): PlanItem {
  return {
    id: 1,
    task_id: 1,
    task_title: 'Fix the hero layout',
    planned_minutes: 30,
    is_mit: false,
    sort_order: 0,
    task_status: 'Todo',
    project_id: null,
    project_title: null,
    ...overrides,
  }
}

export function makePlan(overrides: Partial<Plan> = {}): Plan {
  const items = overrides.items ?? [makePlanItem()]
  return {
    id: 1,
    plan_date: '2026-12-15',
    is_rest_day: false,
    items,
    mit_item_id: items.find((item) => item.is_mit)?.id ?? null,
    task_count: items.length,
    planned_minutes: items.reduce(
      (total, item) => total + (item.planned_minutes ?? 0),
      0,
    ),
    capacity_minutes: 180,
    over_capacity: false,
    read_only: false,
    created_at: '2026-12-15T08:00:00Z',
    updated_at: '2026-12-15T08:00:00Z',
    ...overrides,
  }
}
