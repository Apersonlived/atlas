import type { Momentum } from '../types/models'

const STATE_LABELS: Record<string, string> = {
  kept: 'Kept',
  rest: 'Rest day',
  freeze: 'Freeze used',
  missed: 'Missed',
  neutral: 'No MIT',
  none: 'No plan',
  in_progress: 'In progress',
  no_plan: 'No plan',
  no_mit: 'No MIT yet',
}

function stateLabel(state: string): string {
  return STATE_LABELS[state] ?? 'No plan'
}

function todayLabel(state: string): string {
  if (state === 'kept') return 'Kept today'
  if (state === 'rest') return 'Rest day today'
  if (state === 'in_progress') return 'Today is in progress'
  if (state === 'no_mit') return 'No MIT yet today'
  if (state === 'no_plan') return 'No plan yet today'
  return stateLabel(state)
}

export function MomentumStrip({ momentum }: { momentum: Momentum }) {
  if (!momentum.enabled) {
    return (
      <p className="quiet quiet--footnote">
        Momentum is off. Your plan and history still work the same.
      </p>
    )
  }

  return (
    <section className="momentum" aria-label="Momentum">
      <div className="momentum__head">
        <div className="momentum__streak">
          <span className="momentum__number">{momentum.streak}</span>
          <span className="momentum__unit">
            {momentum.streak === 1 ? 'day in a row' : 'days in a row'}
          </span>
        </div>
        <div className="momentum__meta">
          <span>
            {momentum.freeze_bank}{' '}
            {momentum.freeze_bank === 1 ? 'freeze' : 'freezes'} banked
          </span>
          <span>{todayLabel(momentum.today_state)}</span>
        </div>
      </div>
      <div className="momentum__dots" aria-label="Recent momentum">
        {momentum.days.map((day) => (
          <span
            key={day.day}
            className={`momentum__dot momentum__dot--${day.state}`}
            title={`${day.day}: ${stateLabel(day.state)}`}
            aria-label={`${day.day}: ${stateLabel(day.state)}`}
          />
        ))}
      </div>
      <p className="quiet quiet--footnote">Private to you. Rest days keep the streak quietly.</p>
    </section>
  )
}
