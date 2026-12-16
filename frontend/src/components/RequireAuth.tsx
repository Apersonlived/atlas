import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { useAuth } from '../auth/useAuth'
import { LoadingRows } from './LoadingRows'

export function RequireAuth() {
  const { account, loading } = useAuth()
  const location = useLocation()

  if (loading) {
    return (
      <div className="auth-splash" role="status" aria-label="Checking your session">
        <LoadingRows rows={3} />
      </div>
    )
  }

  if (!account) {
    return <Navigate to="/login" replace state={{ from: location }} />
  }

  return <Outlet />
}
