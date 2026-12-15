import { formatMinutes } from '../utils/format'

interface CapacityBarProps {
  planned: number
  capacity: number
  over: boolean
}

export function CapacityBar({ planned, capacity, over }: CapacityBarProps) {
  const percent =
    capacity > 0 ? Math.min(100, Math.round((planned / capacity) * 100)) : 0

  return (
    <div className="capacity">
      <div className="capacity__text">
        <span>Planned {formatMinutes(planned) || '0m'}</span>
        <span>
          of {formatMinutes(capacity) || '0m'}
          {over ? ' · over capacity' : ''}
        </span>
      </div>
      <div
        className={over ? 'capacity__track capacity__track--over' : 'capacity__track'}
        role="progressbar"
        aria-valuemin={0}
        aria-valuemax={capacity}
        aria-valuenow={Math.min(planned, capacity)}
        aria-valuetext={`${formatMinutes(planned) || '0 minutes'} planned of ${
          formatMinutes(capacity) || '0 minutes'
        }${over ? ', over capacity' : ''}`}
        aria-label={`${formatMinutes(planned) || '0 minutes'} planned of ${
          formatMinutes(capacity) || '0 minutes'
        }`}
      >
        <span className="capacity__fill" style={{ width: `${percent}%` }} />
      </div>
    </div>
  )
}
