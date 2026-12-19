import type { FocusSession } from '../types/models'

/** Seconds the session has run, excluding pauses, using the latest server value. */
export function sessionElapsedSeconds(
  session: FocusSession,
  baseElapsed: number,
  syncedAt: number,
  now: number,
): number {
  if (session.status !== 'active') {
    return baseElapsed
  }
  const extra = Math.max(0, Math.floor((now - syncedAt) / 1000))
  return baseElapsed + extra
}

export function sessionRemainingSeconds(
  session: FocusSession,
  elapsedSeconds: number,
): number | null {
  if (session.planned_minutes === null) {
    return null
  }
  return Math.max(0, session.planned_minutes * 60 - elapsedSeconds)
}

export function sessionOvertimeSeconds(
  session: FocusSession,
  elapsedSeconds: number,
): number | null {
  if (session.planned_minutes === null) {
    return null
  }
  return Math.max(0, elapsedSeconds - session.planned_minutes * 60)
}
