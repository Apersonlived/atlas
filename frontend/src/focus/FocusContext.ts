import { createContext, useContext } from 'react'
import type {
  FocusInterruption,
  FocusInterruptionInput,
  FocusSession,
  FocusSessionStartInput,
} from '../types/models'

export interface FocusContextValue {
  activeSession: FocusSession | null
  loadingActive: boolean
  error: string | null
  baseElapsed: number
  syncedAt: number
  startSession: (input: FocusSessionStartInput) => Promise<FocusSession>
  pauseSession: () => Promise<FocusSession>
  resumeSession: () => Promise<FocusSession>
  recordInterruption: (
    input: FocusInterruptionInput,
  ) => Promise<FocusInterruption>
  finishSession: (note?: string) => Promise<FocusSession>
  abandonSession: (note?: string) => Promise<FocusSession>
  reloadActive: () => Promise<void>
}

export const FocusContext = createContext<FocusContextValue | null>(null)

export function useFocus(): FocusContextValue {
  const context = useContext(FocusContext)
  if (!context) {
    throw new Error('useFocus must be used inside FocusProvider.')
  }
  return context
}
