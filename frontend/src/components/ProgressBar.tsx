import { progressPercent } from '../utils/format'

interface ProgressBarProps {
  completed: number
  total: number
}

export function ProgressBar({ completed, total }: ProgressBarProps) {
  return (
    <div
      className="progress"
      role="progressbar"
      aria-valuemin={0}
      aria-valuemax={total}
      aria-valuenow={completed}
      aria-label={`${completed} of ${total} tasks complete`}
    >
      <span
        className="progress__fill"
        style={{ width: `${progressPercent(completed, total)}%` }}
      />
    </div>
  )
}
