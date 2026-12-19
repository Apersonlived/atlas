import { useCallback, useEffect, useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import { api, ApiError, errorMessage } from '../services/api'
import type {
  FocusInterruptionInput,
  FocusSession,
  FocusSessionStartInput,
} from '../types/models'
import { FocusContext } from './FocusContext'

const FOCUS_SYNC_CHANNEL = 'atlas-focus-sync'

interface FocusSyncMessage {
  type: 'session'
  session: FocusSession | null
}

function publishSession(session: FocusSession | null) {
  if (typeof BroadcastChannel === 'undefined') {
    return
  }
  const channel = new BroadcastChannel(FOCUS_SYNC_CHANNEL)
  channel.postMessage({
    type: 'session',
    session,
  } satisfies FocusSyncMessage)
  channel.close()
}

export function FocusProvider({ children }: { children: ReactNode }) {
  const [activeSession, setActiveSession] = useState<FocusSession | null>(null)
  const [baseElapsed, setBaseElapsed] = useState(0)
  const [syncedAt, setSyncedAt] = useState(() => Date.now())
  const [loadingActive, setLoadingActive] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const applySession = useCallback((session: FocusSession | null) => {
    setActiveSession(session)
    setBaseElapsed(session?.elapsed_seconds ?? 0)
    setSyncedAt(Date.now())
  }, [])

  useEffect(() => {
    if (typeof BroadcastChannel === 'undefined') {
      return
    }
    const channel = new BroadcastChannel(FOCUS_SYNC_CHANNEL)
    channel.onmessage = (event: MessageEvent<FocusSyncMessage>) => {
      if (event.data?.type === 'session') {
        applySession(event.data.session)
      }
    }
    return () => {
      channel.close()
    }
  }, [applySession])

  const hasActiveSession = activeSession !== null
  useEffect(() => {
    window.atlasDesktop?.setFocusActive(hasActiveSession)
  }, [hasActiveSession])

  const reloadActive = useCallback(async () => {
    try {
      const session = await api.getActiveFocusSession()
      applySession(session)
      setError(null)
    } catch (cause) {
      setError(errorMessage(cause))
    } finally {
      setLoadingActive(false)
    }
  }, [applySession])

  useEffect(() => {
    let active = true
    api
      .getActiveFocusSession()
      .then((session) => {
        if (!active) {
          return
        }
        applySession(session)
        setError(null)
      })
      .catch((cause: unknown) => {
        if (active) {
          setError(errorMessage(cause))
        }
      })
      .finally(() => {
        if (active) {
          setLoadingActive(false)
        }
      })
    return () => {
      active = false
    }
  }, [applySession])

  const startSession = useCallback(
    async (input: FocusSessionStartInput): Promise<FocusSession> => {
      try {
        const session = await api.startFocusSession(input)
        applySession(session)
        publishSession(session)
        setError(null)
        return session
      } catch (cause) {
        if (cause instanceof ApiError && cause.activeSession) {
          applySession(cause.activeSession)
        }
        throw cause
      }
    },
    [applySession],
  )

  const pauseSession = useCallback(async (): Promise<FocusSession> => {
    if (!activeSession) {
      throw new Error('There is no active focus session.')
    }
    const updated = await api.pauseFocusSession(activeSession.id)
    applySession(updated)
    publishSession(updated)
    return updated
  }, [activeSession, applySession])

  const resumeSession = useCallback(async (): Promise<FocusSession> => {
    if (!activeSession) {
      throw new Error('There is no active focus session.')
    }
    const updated = await api.resumeFocusSession(activeSession.id)
    applySession(updated)
    publishSession(updated)
    return updated
  }, [activeSession, applySession])

  const recordInterruption = useCallback(
    async (input: FocusInterruptionInput) => {
      if (!activeSession) {
        throw new Error('There is no active focus session.')
      }
      const created = await api.recordFocusInterruption(
        activeSession.id,
        input,
      )
      setActiveSession((current) =>
        current
          ? { ...current, interruptions: [...current.interruptions, created] }
          : current,
      )
      return created
    },
    [activeSession],
  )

  const finishSession = useCallback(
    async (note?: string): Promise<FocusSession> => {
      if (!activeSession) {
        throw new Error('There is no active focus session.')
      }
      const finished = await api.finishFocusSession(activeSession.id, note)
      applySession(null)
      publishSession(null)
      return finished
    },
    [activeSession, applySession],
  )

  const abandonSession = useCallback(
    async (note?: string): Promise<FocusSession> => {
      if (!activeSession) {
        throw new Error('There is no active focus session.')
      }
      const abandoned = await api.abandonFocusSession(activeSession.id, note)
      applySession(null)
      publishSession(null)
      return abandoned
    },
    [activeSession, applySession],
  )

  const value = useMemo(
    () => ({
      activeSession,
      loadingActive,
      error,
      baseElapsed,
      syncedAt,
      startSession,
      pauseSession,
      resumeSession,
      recordInterruption,
      finishSession,
      abandonSession,
      reloadActive,
    }),
    [
      activeSession,
      loadingActive,
      error,
      baseElapsed,
      syncedAt,
      startSession,
      pauseSession,
      resumeSession,
      recordInterruption,
      finishSession,
      abandonSession,
      reloadActive,
    ],
  )

  return (
    <FocusContext.Provider value={value}>{children}</FocusContext.Provider>
  )
}
