import { createContext } from 'react'
import type { Account } from '../types/models'

export interface AuthValue {
  account: Account | null
  loading: boolean
  login: (email: string, password: string) => Promise<void>
  register: (
    email: string,
    password: string,
    inviteCode?: string,
  ) => Promise<void>
  logout: () => Promise<void>
}

export const AuthContext = createContext<AuthValue | null>(null)
