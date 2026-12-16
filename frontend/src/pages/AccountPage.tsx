import { useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/useAuth'
import { PageHeader } from '../components/PageHeader'

export function AccountPage() {
  const { account, logout } = useAuth()
  const navigate = useNavigate()

  async function handleLogout() {
    await logout()
    navigate('/login', { replace: true })
  }

  return (
    <div className="page">
      <PageHeader title="Account" />
      <section className="account-card">
        <div className="account-card__row">
          <div>
            <p className="account-card__label">Signed in as</p>
            <p className="account-card__email">{account?.email ?? ''}</p>
          </div>
          <button
            type="button"
            className="btn btn--ghost"
            onClick={() => {
              void handleLogout()
            }}
          >
            Sign out
          </button>
        </div>
      </section>
    </div>
  )
}
