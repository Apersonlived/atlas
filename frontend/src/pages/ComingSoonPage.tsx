import { Link } from 'react-router-dom'
import { EmptyState } from '../components/EmptyState'
import { PageHeader } from '../components/PageHeader'

const COPY: Record<string, string> = {
  focus: 'Focus sessions arrive in a later milestone.',
  reflect: 'Reflection arrives in a later milestone.',
  inbox: 'The Idea Inbox arrives in a later milestone.',
  calendar: 'The calendar and ICS export arrive in a later milestone.',
  settings: 'Settings and account options arrive in a later milestone.',
  overview: 'Overview arrives with daily planning in the next milestone.',
}

export function ComingSoonPage({ section }: { section: string }) {
  return (
    <div className="page">
      <PageHeader title={section} />
      <EmptyState
        title={
          COPY[section.toLowerCase()] ??
          'This section arrives in a later milestone.'
        }
        action={
          <Link className="btn btn--ghost" to="/">
            Back to Today
          </Link>
        }
      />
    </div>
  )
}
