import type { DailyOutcomeState } from '../types/models'

const OUTCOME_LABELS: Record<DailyOutcomeState, string> = {
  kept: 'Kept',
  rest: 'Rest day',
  freeze: 'Freeze used',
  missed: 'Missed',
  neutral: 'No most important task',
}

export function OutcomeBadge({
  state,
}: {
  state: DailyOutcomeState | null
}) {
  if (state === null) {
    return <span className="outcome outcome--pending">In progress</span>
  }
  return (
    <span className={`outcome outcome--${state}`}>
      {OUTCOME_LABELS[state]}
    </span>
  )
}
