import { useCallback, useId, useState } from 'react'
import type { FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { CalendarFeedCard } from '../components/CalendarFeedCard'
import { ErrorBanner } from '../components/ErrorBanner'
import { LoadingRows } from '../components/LoadingRows'
import { PageHeader } from '../components/PageHeader'
import { useApiData } from '../hooks/useApiData'
import { api, errorMessage } from '../services/api'
import type {
  CommitmentSettings,
  NotificationChannel,
  NotificationEventType,
  NotificationLogEntry,
  NotificationSettings,
  NotificationSettingsUpdate,
} from '../types/models'

const WEEK_STARTS = [
  { value: 0, label: 'Monday' },
  { value: 1, label: 'Tuesday' },
  { value: 2, label: 'Wednesday' },
  { value: 3, label: 'Thursday' },
  { value: 4, label: 'Friday' },
  { value: 5, label: 'Saturday' },
  { value: 6, label: 'Sunday' },
]

const TIMEZONE_SUGGESTIONS = [
  'UTC',
  'America/Los_Angeles',
  'America/Denver',
  'America/Chicago',
  'America/New_York',
  'America/Sao_Paulo',
  'Europe/London',
  'Europe/Berlin',
  'Europe/Paris',
  'Africa/Lagos',
  'Africa/Johannesburg',
  'Asia/Dubai',
  'Asia/Karachi',
  'Asia/Kolkata',
  'Asia/Kathmandu',
  'Asia/Dhaka',
  'Asia/Bangkok',
  'Asia/Singapore',
  'Asia/Tokyo',
  'Australia/Sydney',
  'Pacific/Auckland',
]

const EVENT_LABELS: Record<NotificationEventType, string> = {
  missing_plan: 'Missing daily plan',
  mit_not_started: 'MIT not started',
  due_today: 'Due today',
  close_out: 'Close-out',
  task_reminder: 'Task reminder',
  test: 'Test notification',
}

function errorText(cause: unknown): string {
  return errorMessage(cause)
}

function shortTime(value: string): string {
  return value.slice(0, 5)
}

function normalizeTime(value: string): string {
  return value.length === 5 ? `${value}:00` : value
}

function formatLogTime(value: string): string {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) {
    return ''
  }
  return new Intl.DateTimeFormat(undefined, {
    month: 'short',
    day: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
  }).format(date)
}

function PlanningForm({
  settings,
  onSaved,
}: {
  settings: CommitmentSettings
  onSaved: () => void
}) {
  const capacityId = useId()
  const limitId = useId()
  const timezoneId = useId()
  const timezoneListId = useId()
  const weekStartId = useId()

  const [capacity, setCapacity] = useState(
    String(settings.daily_capacity_minutes),
  )
  const [limit, setLimit] = useState(String(settings.active_project_limit))
  const [timezone, setTimezone] = useState(settings.timezone)
  const [weekStart, setWeekStart] = useState(String(settings.week_start))
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [pending, setPending] = useState(false)

  function applyDeviceTimezone() {
    try {
      const zone = Intl.DateTimeFormat().resolvedOptions().timeZone
      if (zone) {
        setTimezone(zone)
        setNotice(null)
      }
    } catch {
      setNotice('Could not detect this device’s time zone.')
    }
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const capacityValue = Number(capacity)
    if (
      !Number.isInteger(capacityValue) ||
      capacityValue < 1 ||
      capacityValue > 1440
    ) {
      setError('Use a whole number of minutes between 1 and 1440.')
      return
    }
    const limitValue = Number(limit)
    if (!Number.isInteger(limitValue) || limitValue < 1 || limitValue > 50) {
      setError('Use a whole number of active projects between 1 and 50.')
      return
    }
    const timezoneValue = timezone.trim()
    if (timezoneValue === '') {
      setError('Enter a time zone.')
      return
    }

    setPending(true)
    setError(null)
    setNotice(null)
    try {
      const saved = await api.updateCommitmentSettings({
        daily_capacity_minutes: capacityValue,
        active_project_limit: limitValue,
        timezone: timezoneValue,
        week_start: Number(weekStart),
      })
      setTimezone(saved.timezone)
      setWeekStart(String(saved.week_start))
      setNotice('Planning settings saved.')
      onSaved()
    } catch (cause) {
      setError(errorText(cause))
    } finally {
      setPending(false)
    }
  }

  return (
    <form className="form" onSubmit={handleSubmit} noValidate>
      {error ? (
        <p className="form-error" role="alert">
          {error}
        </p>
      ) : null}
      {notice ? (
        <p className="notice" role="status">
          {notice}
        </p>
      ) : null}
      <div className="field-row">
        <div className="field">
          <label htmlFor={capacityId}>Daily capacity (minutes)</label>
          <input
            id={capacityId}
            type="number"
            min={1}
            max={1440}
            step={1}
            value={capacity}
            onChange={(event) => setCapacity(event.target.value)}
          />
          <p className="field__hint">
            Used for workload warnings on daily plans.
          </p>
        </div>
        <div className="field">
          <label htmlFor={limitId}>Active-project limit</label>
          <input
            id={limitId}
            type="number"
            min={1}
            max={50}
            step={1}
            value={limit}
            onChange={(event) => setLimit(event.target.value)}
          />
          <p className="field__hint">
            Only blocks making new Active projects beyond this number.
          </p>
        </div>
      </div>
      <div className="field">
        <label htmlFor={timezoneId}>Time zone</label>
        <div className="input-with-action">
          <input
            id={timezoneId}
            list={timezoneListId}
            value={timezone}
            maxLength={64}
            onChange={(event) => setTimezone(event.target.value)}
            placeholder="IANA time zone, e.g. Asia/Kolkata"
          />
          <datalist id={timezoneListId}>
            {TIMEZONE_SUGGESTIONS.map((zone) => (
              <option key={zone} value={zone} />
            ))}
          </datalist>
          <button
            type="button"
            className="btn btn--ghost btn--small"
            onClick={applyDeviceTimezone}
          >
            Use device time zone
          </button>
        </div>
        <p className="field__hint">
          Notification times and weekly review boundaries use this time zone.
        </p>
      </div>
      <div className="field">
        <label htmlFor={weekStartId}>Week starts on</label>
        <select
          id={weekStartId}
          value={weekStart}
          onChange={(event) => setWeekStart(event.target.value)}
        >
          {WEEK_STARTS.map((day) => (
            <option key={day.value} value={day.value}>
              {day.label}
            </option>
          ))}
        </select>
        <p className="field__hint">
          Weekly review and previous / next week navigation start on this day.
        </p>
      </div>
      <div className="form-actions">
        <button type="submit" className="btn btn--primary" disabled={pending}>
          {pending ? 'Saving…' : 'Save planning settings'}
        </button>
      </div>
    </form>
  )
}

function MomentumForm({
  settings,
  onSaved,
}: {
  settings: CommitmentSettings
  onSaved: () => void
}) {
  const enabledId = useId()
  const [enabled, setEnabled] = useState(settings.momentum_enabled)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [pending, setPending] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setPending(true)
    setError(null)
    setNotice(null)
    try {
      await api.updateCommitmentSettings({ momentum_enabled: enabled })
      setNotice(
        enabled ? 'Momentum enabled.' : 'Momentum disabled. Your history is kept.',
      )
      onSaved()
    } catch (cause) {
      setError(errorText(cause))
    } finally {
      setPending(false)
    }
  }

  return (
    <form className="form" onSubmit={handleSubmit} noValidate>
      <p className="quiet">
        Momentum is optional and private. A day counts toward your streak when
        your most important task is done or you declare a rest day. Freezes
        cover a planned break without breaking the streak. Disabling keeps your
        history.
      </p>
      {error ? (
        <p className="form-error" role="alert">
          {error}
        </p>
      ) : null}
      {notice ? (
        <p className="notice" role="status">
          {notice}
        </p>
      ) : null}
      <div className="field">
        <label className="check-field" htmlFor={enabledId}>
          <input
            id={enabledId}
            type="checkbox"
            checked={enabled}
            onChange={(event) => setEnabled(event.target.checked)}
          />
          <span>Enable momentum</span>
        </label>
        <p className="field__hint">
          Off by default. No countdowns, no public streaks, and a neutral reset
          when a streak restarts.
        </p>
      </div>
      <div className="form-actions">
        <button type="submit" className="btn btn--primary" disabled={pending}>
          {pending ? 'Saving…' : 'Save momentum'}
        </button>
      </div>
    </form>
  )
}

interface NotificationsData {
  settings: NotificationSettings
  logs: NotificationLogEntry[]
}

function NotificationLogList({ logs }: { logs: NotificationLogEntry[] }) {
  if (logs.length === 0) {
    return (
      <p className="quiet">
        No notification activity yet. Deliveries and skips will appear here.
      </p>
    )
  }
  return (
    <ul className="notification-log">
      {logs.map((row) => (
        <li className="notification-log__row" key={row.id}>
          <div className="notification-log__body">
            <span className="notification-log__title">
              {EVENT_LABELS[row.event_type]}
            </span>
            <span className="notification-log__meta">
              {row.event_date}
              {row.detail ? ` · ${row.detail}` : ''}
            </span>
          </div>
          <span
            className={`notification-status notification-status--${row.status}`}
          >
            {row.status}
          </span>
          <span className="notification-log__time">
            {formatLogTime(row.created_at)}
          </span>
        </li>
      ))}
    </ul>
  )
}

function NotificationsBody({
  data,
  onReload,
}: {
  data: NotificationsData
  onReload: () => void
}) {
  const { settings, logs } = data

  const enabledId = useId()
  const channelId = useId()
  const destinationId = useId()
  const quietId = useId()
  const quietStartId = useId()
  const quietEndId = useId()
  const capId = useId()
  const missingPlanId = useId()
  const mitId = useId()
  const dueTodayId = useId()
  const closeOutId = useId()

  const [enabled, setEnabled] = useState(settings.enabled)
  const [channel, setChannel] = useState<NotificationChannel>(settings.channel)
  const [destination, setDestination] = useState(settings.destination ?? '')
  const [quietEnabled, setQuietEnabled] = useState(settings.quiet_hours_enabled)
  const [quietStart, setQuietStart] = useState(shortTime(settings.quiet_start))
  const [quietEnd, setQuietEnd] = useState(shortTime(settings.quiet_end))
  const [dailyCap, setDailyCap] = useState(String(settings.daily_cap))
  const [missingPlanTime, setMissingPlanTime] = useState(
    shortTime(settings.missing_plan_time),
  )
  const [mitTime, setMitTime] = useState(
    shortTime(settings.mit_not_started_time),
  )
  const [dueTodayTime, setDueTodayTime] = useState(
    shortTime(settings.due_today_time),
  )
  const [closeOutTime, setCloseOutTime] = useState(
    shortTime(settings.close_out_time),
  )
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [pending, setPending] = useState(false)
  const [testing, setTesting] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const cap = Number(dailyCap)
    if (!Number.isInteger(cap) || cap < 1 || cap > 50) {
      setError('Daily cap must be a whole number between 1 and 50.')
      return
    }
    const trimmedDestination = destination.trim()
    if (enabled && trimmedDestination === '') {
      setError('Set a destination before enabling notifications.')
      return
    }

    const payload: NotificationSettingsUpdate = {
      enabled,
      channel,
      destination: trimmedDestination === '' ? null : trimmedDestination,
      quiet_hours_enabled: quietEnabled,
      quiet_start: normalizeTime(quietStart),
      quiet_end: normalizeTime(quietEnd),
      daily_cap: cap,
      missing_plan_time: normalizeTime(missingPlanTime),
      mit_not_started_time: normalizeTime(mitTime),
      due_today_time: normalizeTime(dueTodayTime),
      close_out_time: normalizeTime(closeOutTime),
    }

    setPending(true)
    setError(null)
    setNotice(null)
    try {
      const saved = await api.updateNotificationSettings(payload)
      setDestination(saved.destination ?? '')
      setNotice('Notification settings saved.')
      onReload()
    } catch (cause) {
      setError(errorText(cause))
    } finally {
      setPending(false)
    }
  }

  async function handleTest() {
    setTesting(true)
    setError(null)
    setNotice(null)
    try {
      const result = await api.sendTestNotification()
      setNotice(result.detail)
      onReload()
    } catch (cause) {
      setError(errorText(cause))
    } finally {
      setTesting(false)
    }
  }

  const destinationLabel = channel === 'ntfy' ? 'ntfy topic' : 'Telegram chat ID'

  return (
    <div className="notifications-panel">
      <form className="form" onSubmit={handleSubmit} noValidate>
        {error ? (
          <p className="form-error" role="alert">
            {error}
          </p>
        ) : null}
        {notice ? (
          <p className="notice" role="status">
            {notice}
          </p>
        ) : null}

        <div className="field">
          <label className="check-field" htmlFor={enabledId}>
            <input
              id={enabledId}
              type="checkbox"
              checked={enabled}
              onChange={(event) => setEnabled(event.target.checked)}
            />
            <span>Enable notifications</span>
          </label>
          <p className="field__hint">
            Off by default. Messages are generic and never include task titles.
          </p>
        </div>

        <div className="field-row">
          <div className="field">
            <label htmlFor={channelId}>Channel</label>
            <select
              id={channelId}
              value={channel}
              onChange={(event) =>
                setChannel(event.target.value as NotificationChannel)
              }
            >
              <option value="ntfy">ntfy</option>
              <option value="telegram">Telegram</option>
            </select>
          </div>
          <div className="field">
            <label htmlFor={destinationId}>{destinationLabel}</label>
            <input
              id={destinationId}
              value={destination}
              maxLength={255}
              onChange={(event) => setDestination(event.target.value)}
              placeholder={
                channel === 'ntfy' ? 'your-private-topic' : '@your_channel'
              }
            />
          </div>
        </div>
        <p className="field__hint">
          {channel === 'ntfy'
            ? 'ntfy topics use letters, numbers, hyphens, and underscores. Treat the topic as a secret.'
            : 'Telegram chat IDs are numeric or start with @. The server must also have a bot token configured.'}
        </p>

        <div className="field">
          <label className="check-field" htmlFor={quietId}>
            <input
              id={quietId}
              type="checkbox"
              checked={quietEnabled}
              onChange={(event) => setQuietEnabled(event.target.checked)}
            />
            <span>Quiet hours</span>
          </label>
          <div className="field-row">
            <div className="field">
              <label htmlFor={quietStartId}>Quiet hours start</label>
              <input
                id={quietStartId}
                type="time"
                value={quietStart}
                onChange={(event) => setQuietStart(event.target.value)}
                disabled={!quietEnabled}
              />
            </div>
            <div className="field">
              <label htmlFor={quietEndId}>Quiet hours end</label>
              <input
                id={quietEndId}
                type="time"
                value={quietEnd}
                onChange={(event) => setQuietEnd(event.target.value)}
                disabled={!quietEnabled}
              />
            </div>
          </div>
          <p className="field__hint">
            During quiet hours, due notifications are recorded as skipped.
          </p>
        </div>

        <div className="field">
          <label htmlFor={capId}>Daily cap</label>
          <input
            id={capId}
            type="number"
            min={1}
            max={50}
            step={1}
            value={dailyCap}
            onChange={(event) => setDailyCap(event.target.value)}
          />
          <p className="field__hint">
            Maximum notifications sent per day, including test sends. Between 1
            and 50.
          </p>
        </div>

        <fieldset className="settings-fieldset">
          <legend>Daily rhythm (your time zone)</legend>
          <div className="field-row">
            <div className="field">
              <label htmlFor={missingPlanId}>No daily plan by</label>
              <input
                id={missingPlanId}
                type="time"
                value={missingPlanTime}
                onChange={(event) => setMissingPlanTime(event.target.value)}
              />
            </div>
            <div className="field">
              <label htmlFor={mitId}>MIT not started by</label>
              <input
                id={mitId}
                type="time"
                value={mitTime}
                onChange={(event) => setMitTime(event.target.value)}
              />
            </div>
            <div className="field">
              <label htmlFor={dueTodayId}>Due-today summary at</label>
              <input
                id={dueTodayId}
                type="time"
                value={dueTodayTime}
                onChange={(event) => setDueTodayTime(event.target.value)}
              />
            </div>
            <div className="field">
              <label htmlFor={closeOutId}>Close-out at</label>
              <input
                id={closeOutId}
                type="time"
                value={closeOutTime}
                onChange={(event) => setCloseOutTime(event.target.value)}
              />
            </div>
          </div>
          <p className="field__hint">
            Close-out only fires when planned or due-today work is unfinished.
            Task reminders are set on each task.
          </p>
        </fieldset>

        <div className="form-actions">
          <button type="submit" className="btn btn--primary" disabled={pending}>
            {pending ? 'Saving…' : 'Save notification settings'}
          </button>
        </div>
      </form>

      <div className="notifications-test">
        <div>
          <h3 className="panel-card__subheading">Test delivery</h3>
          <p className="quiet quiet--footnote">
            Sends a generic test message using your saved settings.
          </p>
        </div>
        <button
          type="button"
          className="btn btn--ghost btn--small"
          onClick={() => {
            void handleTest()
          }}
          disabled={testing}
        >
          {testing ? 'Sending…' : 'Send test notification'}
        </button>
      </div>

      <div className="notifications-log">
        <h3 className="panel-card__subheading">Recent delivery log</h3>
        <NotificationLogList logs={logs} />
      </div>
    </div>
  )
}

function NotificationsSection() {
  const load = useCallback(async (): Promise<NotificationsData> => {
    const [settings, logs] = await Promise.all([
      api.getNotificationSettings(),
      api.listNotificationLog(20),
    ])
    return { settings, logs }
  }, [])
  const { data, loading, error, reload } = useApiData(load)

  if (loading && !data) {
    return <LoadingRows rows={4} />
  }
  if (error && !data) {
    return <ErrorBanner message={error} onRetry={reload} />
  }
  if (!data) {
    return null
  }
  return (
    <>
      {error ? <ErrorBanner message={error} onRetry={reload} /> : null}
      <NotificationsBody data={data} onReload={reload} />
    </>
  )
}

export function SettingsPage() {
  const loadCommitment = useCallback(
    (): Promise<CommitmentSettings> => api.getCommitmentSettings(),
    [],
  )
  const commitment = useApiData(loadCommitment)

  return (
    <div className="page">
      <PageHeader title="Settings" />
      <p className="quiet">
        Tune planning limits, momentum, notifications, and your calendar feed.
        Changes apply to this account only.
      </p>

      <div className="settings-layout">
        <nav className="settings-nav" aria-label="Settings sections">
          <a href="#settings-planning">Planning</a>
          <a href="#settings-momentum">Momentum</a>
          <a href="#settings-notifications">Notifications</a>
          <a href="#settings-calendar">Calendar</a>
          <a href="#settings-account">Account</a>
          <a href="#settings-about">About</a>
        </nav>

        <div className="settings-sections">
          <section
            id="settings-planning"
            className="panel-card"
            aria-labelledby="settings-planning-title"
          >
            <div className="section__header">
              <h2 id="settings-planning-title">Planning</h2>
            </div>
            {commitment.loading && !commitment.data ? (
              <LoadingRows rows={3} />
            ) : commitment.error && !commitment.data ? (
              <ErrorBanner
                message={commitment.error}
                onRetry={commitment.reload}
              />
            ) : commitment.data ? (
              <>
                {commitment.error ? (
                  <ErrorBanner
                    message={commitment.error}
                    onRetry={commitment.reload}
                  />
                ) : null}
                <PlanningForm
                  settings={commitment.data}
                  onSaved={commitment.reload}
                />
              </>
            ) : null}
          </section>

          <section
            id="settings-momentum"
            className="panel-card"
            aria-labelledby="settings-momentum-title"
          >
            <div className="section__header">
              <h2 id="settings-momentum-title">Momentum</h2>
            </div>
            {commitment.loading && !commitment.data ? (
              <LoadingRows rows={2} />
            ) : commitment.error && !commitment.data ? (
              <ErrorBanner
                message={commitment.error}
                onRetry={commitment.reload}
              />
            ) : commitment.data ? (
              <MomentumForm
                settings={commitment.data}
                onSaved={commitment.reload}
              />
            ) : null}
          </section>

          <section
            id="settings-notifications"
            className="panel-card"
            aria-labelledby="settings-notifications-title"
          >
            <div className="section__header">
              <h2 id="settings-notifications-title">Notifications</h2>
            </div>
            <NotificationsSection />
          </section>

          <section
            id="settings-calendar"
            className="panel-card"
            aria-labelledby="settings-calendar-title"
          >
            <div className="section__header">
              <h2 id="settings-calendar-title">Calendar</h2>
            </div>
            <CalendarFeedCard />
          </section>

          <section
            id="settings-account"
            className="panel-card"
            aria-labelledby="settings-account-title"
          >
            <div className="section__header">
              <h2 id="settings-account-title">Account</h2>
            </div>
            <p className="quiet">
              Your email, data exports (JSON and CSV), and account deletion live
              on the Account page. Deleting your account removes only your own
              data.
            </p>
            <div>
              <Link className="btn btn--ghost btn--small" to="/account">
                Open Account page
              </Link>
            </div>
          </section>

          <section
            id="settings-about"
            className="panel-card"
            aria-labelledby="settings-about-title"
          >
            <div className="section__header">
              <h2 id="settings-about-title">About</h2>
            </div>
            <p className="quiet">
              ATLAS is a personal working system for planning, focus, and
              honest review. Version 1.0, Milestone 5. Inline AI assistance
              arrives in a later milestone and is always optional.
            </p>
          </section>
        </div>
      </div>
    </div>
  )
}
