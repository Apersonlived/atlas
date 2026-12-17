const DAY_MS = 86_400_000

export function localDateString(date = new Date()): string {
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

export function parseDateOnly(value: string): Date {
  const [year, month, day] = value.split('-').map(Number)
  return new Date(year, month - 1, day)
}

export function addDays(value: string, days: number): string {
  const date = parseDateOnly(value)
  date.setDate(date.getDate() + days)
  return localDateString(date)
}

export function formatShortDate(value: string): string {
  const date = parseDateOnly(value)
  const sameYear = date.getFullYear() === new Date().getFullYear()
  return new Intl.DateTimeFormat(
    undefined,
    sameYear
      ? { month: 'short', day: 'numeric' }
      : { month: 'short', day: 'numeric', year: 'numeric' },
  ).format(date)
}

export function formatLongDate(date = new Date()): string {
  return new Intl.DateTimeFormat(undefined, {
    weekday: 'short',
    month: 'short',
    day: 'numeric',
  }).format(date)
}

export function formatDue(value: string | null): string {
  if (!value) {
    return ''
  }

  const today = localDateString()
  if (value === today) {
    return 'Due today'
  }

  const difference = Math.round(
    (Date.parse(`${value}T00:00:00Z`) -
      Date.parse(`${today}T00:00:00Z`)) /
      DAY_MS,
  )

  if (difference < 0) {
    const days = Math.abs(difference)
    return days === 1 ? 'Overdue · yesterday' : `Overdue · ${days} days ago`
  }

  return `Due ${formatShortDate(value)}`
}

export function daysFromToday(value: string): number {
  const today = localDateString()
  return Math.round(
    (Date.parse(`${value}T00:00:00Z`) -
      Date.parse(`${today}T00:00:00Z`)) /
      DAY_MS,
  )
}

export function formatMinutes(minutes: number | null): string {
  if (minutes === null || minutes <= 0) {
    return ''
  }

  const hours = Math.floor(minutes / 60)
  const remainder = minutes % 60
  if (hours === 0) {
    return `${remainder}m`
  }
  if (remainder === 0) {
    return `${hours}h`
  }
  return `${hours}h ${remainder}m`
}

export function progressPercent(completed: number, total: number): number {
  if (total <= 0) {
    return 0
  }
  return Math.round((completed / total) * 100)
}

export function formatMinuteCount(minutes: number): string {
  if (minutes <= 0) {
    return '0m'
  }
  return formatMinutes(minutes)
}

export function formatSecondsAsMinutes(seconds: number): string {
  if (seconds <= 0) {
    return '0m'
  }
  return formatMinutes(Math.round(seconds / 60)) || '<1m'
}

export function formatTimer(totalSeconds: number): string {
  const safe = Math.max(0, Math.floor(totalSeconds))
  const hours = Math.floor(safe / 3600)
  const minutes = Math.floor((safe % 3600) / 60)
  const seconds = safe % 60
  const minutesPart = String(minutes).padStart(2, '0')
  const secondsPart = String(seconds).padStart(2, '0')
  if (hours > 0) {
    return `${hours}:${minutesPart}:${secondsPart}`
  }
  return `${minutesPart}:${secondsPart}`
}

export function formatReminder(value: string | null): string {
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
    hour: 'numeric',
    minute: '2-digit',
  }).format(date)
}

export function startOfWeek(
  value = localDateString(),
  weekStart = 0,
): string {
  const date = parseDateOnly(value)
  const pythonWeekday = (date.getDay() + 6) % 7
  const offset = (pythonWeekday - weekStart + 7) % 7
  date.setDate(date.getDate() - offset)
  return localDateString(date)
}

export function greetingFor(date = new Date()): string {
  const hour = date.getHours()
  if (hour < 12) {
    return 'Good morning'
  }
  if (hour < 18) {
    return 'Good afternoon'
  }
  return 'Good evening'
}
