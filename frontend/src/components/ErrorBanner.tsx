import { AlertIcon } from './Icons'

interface ErrorBannerProps {
  message: string
  onRetry?: () => void
}

export function ErrorBanner({ message, onRetry }: ErrorBannerProps) {
  return (
    <div className="banner banner--error" role="alert">
      <span className="banner__icon">
        <AlertIcon />
      </span>
      <p className="banner__text">{message}</p>
      {onRetry ? (
        <button type="button" className="btn btn--ghost btn--small" onClick={onRetry}>
          Retry
        </button>
      ) : null}
    </div>
  )
}
