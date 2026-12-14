import { Link } from 'react-router-dom'
import { EmptyState } from '../components/EmptyState'

export function NotFoundPage() {
  return (
    <div className="page">
      <EmptyState
        title="That page does not exist."
        action={
          <Link className="btn btn--primary" to="/">
            Back to Today
          </Link>
        }
      />
    </div>
  )
}
