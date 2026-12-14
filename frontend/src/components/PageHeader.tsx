import type { ReactNode } from 'react'

interface PageHeaderProps {
  title: string
  count?: number
  children?: ReactNode
}

export function PageHeader({ title, count, children }: PageHeaderProps) {
  return (
    <header className="page-header">
      <h1 className="page-header__title">
        {title}
        {count !== undefined ? (
          <span className="page-header__count">{count}</span>
        ) : null}
      </h1>
      {children ? <div className="page-header__actions">{children}</div> : null}
    </header>
  )
}
