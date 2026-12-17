import { useCallback, useId, useState } from 'react'
import { CalendarFeedCard } from '../components/CalendarFeedCard'
import { EmptyState } from '../components/EmptyState'
import { ErrorBanner } from '../components/ErrorBanner'
import { LoadingRows } from '../components/LoadingRows'
import { PageHeader } from '../components/PageHeader'
import { useApiData } from '../hooks/useApiData'
import { api } from '../services/api'
import type { CalendarUpcoming } from '../types/models'
import { parseDateOnly } from '../utils/format'

function formatDayHeading(value: string): string {
  return new Intl.DateTimeFormat(undefined, {
    weekday: 'long',
    month: 'short',
    day: 'numeric',
  }).format(parseDateOnly(value))
}

export function CalendarPage() {
  const dueToggleId = useId()
  const plannedToggleId = useId()
  const [includeDue, setIncludeDue] = useState(true)
  const [includePlanned, setIncludePlanned] = useState(true)

  const load = useCallback(
    (): Promise<CalendarUpcoming> =>
      api.getCalendarUpcoming({
        include_due: includeDue,
        include_planned: includePlanned,
      }),
    [includeDue, includePlanned],
  )
  const { data, loading, error, reload } = useApiData(load)

  const exportUrl = api.calendarExportUrl({
    include_due: includeDue,
    include_planned: includePlanned,
  })

  return (
    <div className="page">
      <PageHeader title="Calendar" />
      <p className="quiet">
        See what is ahead and carry ATLAS into the calendar app you already
        use. Visibility, not synchronization.
      </p>

      <section className="panel-card" aria-label="Calendar preview">
        <div className="section__header">
          <h2>Include in calendar</h2>
        </div>
        <div className="toggle-row">
          <label className="check-field" htmlFor={dueToggleId}>
            <input
              id={dueToggleId}
              type="checkbox"
              checked={includeDue}
              onChange={(event) => setIncludeDue(event.target.checked)}
            />
            <span>Due dates</span>
          </label>
          <label className="check-field" htmlFor={plannedToggleId}>
            <input
              id={plannedToggleId}
              type="checkbox"
              checked={includePlanned}
              onChange={(event) => setIncludePlanned(event.target.checked)}
            />
            <span>Planned days</span>
          </label>
        </div>
        <p className="quiet quiet--footnote">
          These choices apply to the preview, the download, and the feed link.
        </p>
      </section>

      <section className="panel-card" aria-label="Next 7 days">
        <div className="section__header">
          <h2>Next 7 days</h2>
        </div>
        {loading && !data ? (
          <LoadingRows rows={3} />
        ) : error && !data ? (
          <ErrorBanner message={error} onRetry={reload} />
        ) : data && data.days.length > 0 ? (
          <>
            {error ? <ErrorBanner message={error} onRetry={reload} /> : null}
            <div className="calendar-days">
              {data.days.map((day) => (
                <div className="calendar-day" key={day.date}>
                  <h3 className="calendar-day__heading">
                    {formatDayHeading(day.date)}
                  </h3>
                  <ul className="calendar-day__events">
                    {day.events.map((event, index) => (
                      <li
                        className="calendar-event"
                        key={`${day.date}:${event.kind}:${event.title}:${index}`}
                      >
                        <span className="calendar-event__title">
                          {event.title}
                        </span>
                        <span className="calendar-event__kind">
                          {event.kind === 'due' ? 'Due' : 'Plan'}
                        </span>
                        {event.lines.length > 0 ? (
                          <ul className="calendar-event__lines">
                            {event.lines.map((line, lineIndex) => (
                              <li key={`${line}:${lineIndex}`}>{line}</li>
                            ))}
                          </ul>
                        ) : null}
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          </>
        ) : (
          <EmptyState title="Nothing due or planned in the next 7 days." />
        )}
      </section>

      <section className="panel-card" aria-label="Download calendar file">
        <div className="section__header">
          <h2>Download .ics</h2>
        </div>
        <p className="quiet">
          Import the file into Google Calendar, Apple Calendar, or another app
          that supports ICS. Events are all-day entries; completed tasks and
          past daily plans stay as history.
        </p>
        <div>
          <a
            className="btn btn--primary btn--small"
            href={exportUrl}
            download
          >
            Download .ics
          </a>
        </div>
      </section>

      <section className="panel-card" aria-label="Calendar feed">
        <div className="section__header">
          <h2>Calendar feed</h2>
        </div>
        <CalendarFeedCard />
      </section>

      <section className="panel-card" aria-label="Calendar app instructions">
        <div className="section__header">
          <h2>Using the link</h2>
        </div>
        <ul className="guide-list">
          <li>
            <strong>Google Calendar:</strong> Settings → Import &amp; export →
            Add calendar → From URL, then paste the feed link.
          </li>
          <li>
            <strong>Apple Calendar:</strong> File → New Calendar Subscription,
            then paste the feed link.
          </li>
          <li>
            Calendar apps refresh on their own schedule.{' '}
            <strong>Updates can take time</strong> to appear.
          </li>
        </ul>
      </section>
    </div>
  )
}
