import { useCallback, useEffect, useState } from 'react'
import { ApiError, errorMessage } from '../services/api'

export interface ApiData<T> {
  data: T | null
  loading: boolean
  error: string | null
  errorStatus: number | null
  reload: () => void
}

export function useApiData<T>(load: () => Promise<T>): ApiData<T> {
  const [data, setData] = useState<T | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [errorStatus, setErrorStatus] = useState<number | null>(null)
  const [version, setVersion] = useState(0)

  useEffect(() => {
    let active = true

    load()
      .then((result) => {
        if (active) {
          setData(result)
          setError(null)
          setErrorStatus(null)
          setLoading(false)
        }
      })
      .catch((cause: unknown) => {
        if (active) {
          setError(errorMessage(cause))
          setErrorStatus(cause instanceof ApiError ? cause.status : null)
          setLoading(false)
        }
      })

    return () => {
      active = false
    }
  }, [load, version])

  const reload = useCallback(() => {
    setVersion((current) => current + 1)
  }, [])

  return { data, loading, error, errorStatus, reload }
}
