import type { ReactNode } from 'react'
import { SproutArt } from './Icons'

interface EmptyStateProps {
  title: string
  action?: ReactNode
}

export function EmptyState({ title, action }: EmptyStateProps) {
  return (
    <div className="empty">
      <span className="empty__art">
        <SproutArt />
      </span>
      <p className="empty__title">{title}</p>
      {action ? <div className="empty__action">{action}</div> : null}
    </div>
  )
}
