import { useCallback, useState } from 'react'
import { useApiData } from '../hooks/useApiData'
import { api, errorMessage } from '../services/api'
import type { CalendarFeedStatus } from '../types/models'
import { ConfirmDialog } from './ConfirmDialog'
import { ErrorBanner } from './ErrorBanner'
import { LoadingRows } from './LoadingRows'

function maskFeedUrl(url: string): string {
  return url.replace(/\/feed\/[^/]+\.ics$/, '/feed/••••••••.ics')
}

function formatCreated(value: string | null): string {
  if (!value) {
    return ''
  }
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) {
    return ''
  }
  return new Intl.DateTimeFormat(undefined, {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  }).format(date)
}

async function copyText(value: string): Promise<boolean> {
  if (typeof navigator === 'undefined' || !navigator.clipboard) {
    return false
  }
  try {
    await navigator.clipboard.writeText(value)
    return true
  } catch {
    return false
  }
}

export function CalendarFeedCard() {
  const load = useCallback(
    (): Promise<CalendarFeedStatus> => api.getCalendarFeed(),
    [],
  )
  const { data, loading, error, reload } = useApiData(load)
  const [revealed, setRevealed] = useState(false)
  const [notice, setNotice] = useState<string | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [confirmRotate, setConfirmRotate] = useState(false)
  const [confirmRevoke, setConfirmRevoke] = useState(false)

  async function handleCreate() {
    setBusy(true)
    setActionError(null)
    setNotice(null)
    try {
      await api.createCalendarFeed()
      setNotice('Calendar feed created. Keep the link private.')
      reload()
    } catch (cause) {
      setActionError(errorMessage(cause))
    } finally {
      setBusy(false)
    }
  }

  async function handleRotate() {
    await api.rotateCalendarFeed()
    setConfirmRotate(false)
    setRevealed(false)
    setNotice('Feed link rotated. The old link no longer works.')
    reload()
  }

  async function handleRevoke() {
    await api.revokeCalendarFeed()
    setConfirmRevoke(false)
    setRevealed(false)
    setNotice('Calendar feed turned off. The old link no longer works.')
    reload()
  }

  async function handleCopy() {
    if (!data?.url) {
      return
    }
    const copied = await copyText(data.url)
    setNotice(
      copied
        ? 'Feed link copied.'
        : 'Could not copy automatically. Reveal the link and copy it manually.',
    )
  }

  if (loading && !data) {
    return <LoadingRows rows={2} />
  }

  if (error && !data) {
    return <ErrorBanner message={error} onRetry={reload} />
  }

  if (!data) {
    return null
  }

  const created = formatCreated(data.token_created_at)

  return (
    <div className="feed-card__body">
      {error ? <ErrorBanner message={error} onRetry={reload} /> : null}
      {notice ? (
        <p className="notice" role="status">
          {notice}
        </p>
      ) : null}
      {actionError ? (
        <p className="form-error" role="alert">
          {actionError}
        </p>
      ) : null}

      {data.active && data.url ? (
        <>
          <p className="quiet">
            Subscribe from your calendar app with this private link.
            {created ? ` Created ${created}.` : ''}
          </p>
          <div className="feed-url">
            <code className="feed-url__value" aria-label="Calendar feed URL">
              {revealed ? data.url : maskFeedUrl(data.url)}
            </code>
            <div className="feed-url__actions">
              <button
                type="button"
                className="btn btn--ghost btn--small"
                onClick={() => setRevealed((current) => !current)}
                aria-pressed={revealed}
              >
                {revealed ? 'Hide' : 'Reveal'}
              </button>
              <button
                type="button"
                className="btn btn--ghost btn--small"
                onClick={() => {
                  void handleCopy()
                }}
              >
                Copy
              </button>
            </div>
          </div>
          <div className="feed-actions">
            <button
              type="button"
              className="btn btn--ghost btn--small"
              onClick={() => setConfirmRotate(true)}
              disabled={busy}
            >
              Rotate token
            </button>
            <button
              type="button"
              className="btn btn--danger-text btn--small"
              onClick={() => setConfirmRevoke(true)}
              disabled={busy}
            >
              Turn off feed
            </button>
          </div>
          <p className="quiet quiet--footnote">
            Anyone with this link can see your calendar. Rotate it if it leaks.
          </p>
        </>
      ) : (
        <>
          <p className="quiet">
            Create a private subscription link to read your ATLAS calendar in
            Google Calendar or Apple Calendar. The link works without signing
            in, so treat it like a password.
          </p>
          <div>
            <button
              type="button"
              className="btn btn--primary btn--small"
              onClick={() => {
                void handleCreate()
              }}
              disabled={busy}
            >
              {busy ? 'Creating…' : 'Create calendar feed'}
            </button>
          </div>
          <p className="quiet quiet--footnote">
            Anyone with this link can see your calendar. Rotate it if it leaks.
          </p>
        </>
      )}

      <ConfirmDialog
        open={confirmRotate}
        title="Rotate feed link"
        message="Replace the current calendar link? The old link stops working immediately, and every calendar app will need the new link."
        confirmLabel="Rotate token"
        pendingLabel="Rotating…"
        onCancel={() => setConfirmRotate(false)}
        onConfirm={handleRotate}
      />
      <ConfirmDialog
        open={confirmRevoke}
        title="Turn off calendar feed"
        message="Turn off the calendar feed? The current link stops working immediately. You can create a new one later."
        confirmLabel="Turn off feed"
        pendingLabel="Turning off…"
        onCancel={() => setConfirmRevoke(false)}
        onConfirm={handleRevoke}
      />
    </div>
  )
}
