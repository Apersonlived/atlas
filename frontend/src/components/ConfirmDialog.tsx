import { useState } from 'react'
import type { ReactNode } from 'react'
import { errorMessage } from '../services/api'
import { Modal } from './Modal'

interface ConfirmDialogProps {
  open: boolean
  title: string
  message: ReactNode
  confirmLabel: string
  pendingLabel?: string
  onCancel: () => void
  onConfirm: () => Promise<void>
}

export function ConfirmDialog(props: ConfirmDialogProps) {
  if (!props.open) {
    return null
  }
  return <ConfirmDialogBody {...props} />
}

function ConfirmDialogBody({
  title,
  message,
  confirmLabel,
  pendingLabel = 'Deleting…',
  onCancel,
  onConfirm,
}: Omit<ConfirmDialogProps, 'open'>) {
  const [pending, setPending] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function handleConfirm() {
    setPending(true)
    setError(null)
    try {
      await onConfirm()
    } catch (cause) {
      setError(errorMessage(cause))
      setPending(false)
    }
  }

  return (
    <Modal open title={title} onClose={onCancel}>
      <p className="confirm__text">{message}</p>
      {error ? (
        <p className="form-error" role="alert">
          {error}
        </p>
      ) : null}
      <div className="form-actions">
        <button
          type="button"
          className="btn btn--ghost"
          onClick={onCancel}
          disabled={pending}
        >
          Cancel
        </button>
        <button
          type="button"
          className="btn btn--danger"
          onClick={handleConfirm}
          disabled={pending}
        >
          {pending ? pendingLabel : confirmLabel}
        </button>
      </div>
    </Modal>
  )
}
