import { useCallback, useState } from 'react'
import { Link } from 'react-router-dom'
import { ConfirmDialog } from '../components/ConfirmDialog'
import { EmptyState } from '../components/EmptyState'
import { ErrorBanner } from '../components/ErrorBanner'
import { IdeaCaptureForm } from '../components/IdeaCaptureForm'
import { LoadingRows } from '../components/LoadingRows'
import { Modal } from '../components/Modal'
import { PageHeader } from '../components/PageHeader'
import { PromoteIdeaForm } from '../components/PromoteIdeaForm'
import { useApiData } from '../hooks/useApiData'
import { api, errorMessage } from '../services/api'
import type { Idea } from '../types/models'

type InboxView = 'parked' | 'history'

function formatCaptured(value: string): string {
  return new Intl.DateTimeFormat(undefined, {
    month: 'short',
    day: 'numeric',
  }).format(new Date(value))
}

function ideaStatusClass(idea: Idea): string {
  return idea.status === 'promoted' ? 'idea-badge--promoted' : 'idea-badge--discarded'
}

export function InboxPage() {
  const load = useCallback(() => api.listIdeas(), [])
  const { data, loading, error, reload } = useApiData(load)

  const [view, setView] = useState<InboxView>('parked')
  const [promoting, setPromoting] = useState<Idea | null>(null)
  const [purging, setPurging] = useState<Idea | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)

  const ideas = data ?? []
  const parked = ideas.filter((idea) => idea.status === 'parked')
  const history = ideas.filter((idea) => idea.status !== 'parked')
  const visible = view === 'parked' ? parked : history

  async function handleDiscard(idea: Idea) {
    setActionError(null)
    try {
      await api.discardIdea(idea.id)
      setNotice(`"${idea.title}" moved to History. It stays there until you delete it.`)
      reload()
    } catch (cause) {
      setActionError(errorMessage(cause))
    }
  }

  async function handlePurge() {
    if (!purging) {
      return
    }
    await api.deleteIdea(purging.id)
    setPurging(null)
    setNotice('Idea permanently deleted.')
    reload()
  }

  return (
    <div className="page">
      <PageHeader title="Idea Inbox" count={parked.length} />
      <p className="quiet">A quiet shelf for sparks that can wait.</p>

      <IdeaCaptureForm
        onCaptured={() => {
          setNotice(null)
          reload()
        }}
      />

      <div
        className="chips"
        role="group"
        aria-label="Choose parked ideas or history"
      >
        <button
          type="button"
          className={view === 'parked' ? 'chip chip--active' : 'chip'}
          aria-pressed={view === 'parked'}
          onClick={() => setView('parked')}
        >
          Parked ({parked.length})
        </button>
        <button
          type="button"
          className={view === 'history' ? 'chip chip--active' : 'chip'}
          aria-pressed={view === 'history'}
          onClick={() => setView('history')}
        >
          History ({history.length})
        </button>
      </div>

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
      {error ? <ErrorBanner message={error} onRetry={reload} /> : null}

      {loading && !data ? (
        <LoadingRows rows={3} />
      ) : visible.length === 0 ? (
        <EmptyState
          title={
            view === 'parked'
              ? 'Nothing parked right now. That is a calm place to be.'
              : 'Promoted and discarded ideas will gather here.'
          }
        />
      ) : (
        <div className="idea-list" role="list">
          {visible.map((idea) => (
            <article className="idea-row" key={idea.id} role="listitem">
              <div className="idea-row__body">
                <div className="idea-row__heading">
                  <h2 className="idea-row__title">{idea.title}</h2>
                  {idea.status !== 'parked' ? (
                    <span className={`idea-badge ${ideaStatusClass(idea)}`}>
                      {idea.status === 'promoted' ? 'Promoted' : 'Discarded'}
                    </span>
                  ) : null}
                </div>
                {idea.note ? (
                  <p className="idea-row__note">{idea.note}</p>
                ) : null}
                <p className="idea-row__meta">
                  Captured {formatCaptured(idea.created_at)}
                  {idea.status === 'promoted' && !idea.project_id
                    ? ' · The project was deleted'
                    : ''}
                </p>
              </div>

              <div className="idea-row__actions">
                {idea.status === 'parked' ? (
                  <>
                    <button
                      type="button"
                      className="btn btn--ghost btn--small"
                      onClick={() => {
                        setNotice(null)
                        setPromoting(idea)
                      }}
                    >
                      Promote
                    </button>
                    <button
                      type="button"
                      className="btn btn--ghost btn--small"
                      onClick={() => {
                        void handleDiscard(idea)
                      }}
                    >
                      Discard
                    </button>
                  </>
                ) : (
                  <>
                    {idea.status === 'promoted' && idea.project_id ? (
                      <Link
                        className="btn btn--ghost btn--small"
                        to={`/projects/${idea.project_id}`}
                      >
                        Open project
                      </Link>
                    ) : null}
                    <button
                      type="button"
                      className="btn btn--danger-text btn--small"
                      onClick={() => {
                        setNotice(null)
                        setPurging(idea)
                      }}
                    >
                      Delete permanently
                    </button>
                  </>
                )}
              </div>
            </article>
          ))}
        </div>
      )}

      <Modal
        open={promoting !== null}
        title="Promote idea"
        onClose={() => setPromoting(null)}
      >
        {promoting ? (
          <PromoteIdeaForm
            idea={promoting}
            onCancel={() => setPromoting(null)}
            onPromoted={(promoted) => {
              setPromoting(null)
              setNotice(`Created a project from "${promoted.title}".`)
              reload()
            }}
          />
        ) : null}
      </Modal>

      <ConfirmDialog
        open={purging !== null}
        title="Delete idea permanently"
        message={
          purging
            ? `Permanently delete "${purging.title}"? ${
                purging.status === 'promoted'
                  ? 'The linked project is not deleted.'
                  : 'This cannot be undone.'
              }`
            : ''
        }
        confirmLabel="Delete permanently"
        pendingLabel="Deleting…"
        onCancel={() => setPurging(null)}
        onConfirm={handlePurge}
      />
    </div>
  )
}
