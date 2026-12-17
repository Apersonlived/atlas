import type {
  FocusInterruptionCategory,
  FocusSessionStatus,
} from '../types/models'

export const INTERRUPTION_CATEGORIES: {
  value: FocusInterruptionCategory
  label: string
}[] = [
  { value: 'internal', label: 'Internal distraction' },
  { value: 'external', label: 'External interruption' },
  { value: 'break', label: 'Break' },
  { value: 'other', label: 'Other' },
]

const CATEGORY_LABELS: Record<FocusInterruptionCategory, string> = {
  internal: 'Internal distraction',
  external: 'External interruption',
  break: 'Break',
  other: 'Other',
}

const STATUS_LABELS: Record<FocusSessionStatus, string> = {
  active: 'Focusing',
  paused: 'Paused',
  completed: 'Completed',
  abandoned: 'Abandoned',
}

export function interruptionCategoryLabel(
  category: FocusInterruptionCategory,
): string {
  return CATEGORY_LABELS[category]
}

export function focusStatusLabel(status: FocusSessionStatus): string {
  return STATUS_LABELS[status]
}

export function formatSessionWhen(value: string): string {
  return new Intl.DateTimeFormat(undefined, {
    month: 'short',
    day: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
  }).format(new Date(value))
}
