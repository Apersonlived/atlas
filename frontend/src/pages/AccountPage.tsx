import { useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/useAuth'
import { PageHeader } from '../components/PageHeader'
import { api } from '../services/api'
import type { ExportEntity } from '../types/models'

const CSV_EXPORTS: { entity: ExportEntity; label: string }[] = [
  { entity: 'projects', label: 'Projects' },
  { entity: 'tasks', label: 'Tasks' },
  { entity: 'ideas', label: 'Ideas' },
  { entity: 'daily-plans', label: 'Daily plans' },
  { entity: 'daily-plan-items', label: 'Plan items' },
  { entity: 'daily-outcomes', label: 'Daily outcomes' },
]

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

      <section className="account-card">
        <div className="account-card__section">
          <h2 className="account-card__heading">Export your data</h2>
          <p className="quiet">
            Download a copy of this account. The JSON bundle is complete; each
            CSV file opens in a spreadsheet.
          </p>
          <div className="export-grid">
            <a
              className="btn btn--primary btn--small"
              href={api.exportJsonUrl()}
              download
            >
              JSON bundle
            </a>
            {CSV_EXPORTS.map(({ entity, label }) => (
              <a
                key={entity}
                className="btn btn--ghost btn--small"
                href={api.exportCsvUrl(entity)}
                download
              >
                {label} CSV
              </a>
            ))}
          </div>
        </div>
      </section>
    </div>
  )
}
