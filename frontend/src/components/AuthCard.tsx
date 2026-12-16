import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { AtlasMarkIcon } from './Icons'

interface AuthCardProps {
  eyebrow: string
  title: string
  children: ReactNode
}

export function AuthCard({ eyebrow, title, children }: AuthCardProps) {
  return (
    <div className="auth-page">
      <div className="auth-card">
        <Link to="/" className="auth-card__brand" aria-label="ATLAS home">
          <span className="brand__mark">
            <AtlasMarkIcon size={22} />
          </span>
          <span className="brand__word">ATLAS</span>
        </Link>
        <div>
          <p className="auth-card__eyebrow">{eyebrow}</p>
          <h1 className="auth-card__title">{title}</h1>
        </div>
        {children}
      </div>
    </div>
  )
}
