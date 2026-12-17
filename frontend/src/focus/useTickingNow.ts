import { useEffect, useState } from 'react'

/** A ticking clock that only runs while enabled. */
export function useTickingNow(enabled = true): number {
  const [now, setNow] = useState(() => Date.now())

  useEffect(() => {
    if (!enabled) {
      return
    }
    const id = window.setInterval(() => setNow(Date.now()), 1000)
    return () => window.clearInterval(id)
  }, [enabled])

  return now
}
