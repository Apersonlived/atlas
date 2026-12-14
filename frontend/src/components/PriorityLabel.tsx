import type { Priority } from '../types/models'

const PRIORITY_CLASS: Record<Priority, string> = {
  Low: 'priority--low',
  Medium: 'priority--medium',
  High: 'priority--high',
}

export function PriorityLabel({ priority }: { priority: Priority }) {
  return (
    <span className={`priority ${PRIORITY_CLASS[priority]}`}>
      <span className="priority__dot" aria-hidden="true" />
      {priority}
    </span>
  )
}
