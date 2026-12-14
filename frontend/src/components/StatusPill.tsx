import type { ProjectStatus, TaskStatus } from '../types/models'

type Status = ProjectStatus | TaskStatus

const STATUS_CLASS: Record<Status, string> = {
  Planned: 'pill--planned',
  Active: 'pill--active',
  'On Hold': 'pill--on-hold',
  Completed: 'pill--completed',
  Archived: 'pill--archived',
  Todo: 'pill--todo',
  'In Progress': 'pill--in-progress',
}

export function StatusPill({ status }: { status: Status }) {
  return <span className={`pill ${STATUS_CLASS[status]}`}>{status}</span>
}
