import { useCallback, useEffect, useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import { api } from '../services/api'
import type { Account } from '../types/models'
import { AuthContext } from './AuthContext'

export function AuthProvider({ children }: { children: ReactNode }) {
  const [account, setAccount] = useState<Account | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let active = true

    api
      .getAccount()
      .then((value) => {
        if (active) {
          setAccount(value)
        }
      })
      .catch(() => {
        if (active) {
          setAccount(null)
        }
      })
      .finally(() => {
        if (active) {
          setLoading(false)
        }
      })

    return () => {
      active = false
    }
  }, [])

  useEffect(() => {
    const handleUnauthorized = () => setAccount(null)
    window.addEventListener('atlas:unauthorized', handleUnauthorized)
    return () => window.removeEventListener('atlas:unauthorized', handleUnauthorized)
  }, [])

  const login = useCallback(async (email: string, password: string) => {
    const value = await api.login({ email, password })
    setAccount(value)
  }, [])

  const register = useCallback(
    async (email: string, password: string, inviteCode?: string) => {
      const value = await api.register({
        email,
        password,
        ...(inviteCode ? { invite_code: inviteCode } : {}),
      })
      setAccount(value)
    },
    [],
  )

  const logout = useCallback(async () => {
    try {
      await api.logout()
    } finally {
      setAccount(null)
    }
  }, [])

  const value = useMemo(
    () => ({ account, loading, login, register, logout }),
    [account, loading, login, register, logout],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
