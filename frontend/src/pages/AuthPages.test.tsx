import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'
import App from '../App'
import { AuthProvider } from '../auth/AuthProvider'
import { AccountPage } from './AccountPage'
import { LoginPage } from './LoginPage'
import { RegisterPage } from './RegisterPage'
import { api, ApiError } from '../services/api'
import type { Account } from '../types/models'

const account: Account = {
  id: 1,
  email: 'owner@example.com',
  created_at: '2026-12-16T10:00:00Z',
}

afterEach(() => {
  vi.restoreAllMocks()
})

describe('authentication', () => {
  it('redirects an unauthenticated visitor to sign in and returns them after login', async () => {
    const user = userEvent.setup()
    vi.spyOn(api, 'getAccount').mockRejectedValue(
      new ApiError(401, 'Please sign in to continue.'),
    )
    const login = vi.spyOn(api, 'login').mockResolvedValue(account)
    vi.spyOn(api, 'listProjects').mockResolvedValue([])

    render(
      <MemoryRouter initialEntries={['/projects']}>
        <AuthProvider>
          <App />
        </AuthProvider>
      </MemoryRouter>,
    )

    expect(
      await screen.findByRole('heading', { name: 'Sign in to your atlas.' }),
    ).toBeInTheDocument()

    await user.type(screen.getByLabelText('Email'), 'owner@example.com')
    await user.type(screen.getByLabelText('Password'), 'correct horse battery')
    await user.click(screen.getByRole('button', { name: 'Sign in' }))

    await waitFor(() => {
      expect(login).toHaveBeenCalledWith({
        email: 'owner@example.com',
        password: 'correct horse battery',
      })
    })
    expect(
      await screen.findByRole('heading', { name: /Projects/ }),
    ).toBeInTheDocument()
  })

  it('shows a clear message when sign-in fails', async () => {
    const user = userEvent.setup()
    vi.spyOn(api, 'getAccount').mockRejectedValue(
      new ApiError(401, 'Please sign in to continue.'),
    )
    vi.spyOn(api, 'login').mockRejectedValue(
      new ApiError(401, 'Email or password is incorrect.'),
    )

    render(
      <MemoryRouter initialEntries={['/login']}>
        <AuthProvider>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
          </Routes>
        </AuthProvider>
      </MemoryRouter>,
    )

    await user.type(await screen.findByLabelText('Email'), 'owner@example.com')
    await user.type(screen.getByLabelText('Password'), 'wrong password value')
    await user.click(screen.getByRole('button', { name: 'Sign in' }))

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Email or password is incorrect.',
    )
  })

  it('registers an account with an optional invite code', async () => {
    const user = userEvent.setup()
    vi.spyOn(api, 'getAccount').mockRejectedValue(
      new ApiError(401, 'Please sign in to continue.'),
    )
    const register = vi.spyOn(api, 'register').mockResolvedValue(account)

    render(
      <MemoryRouter initialEntries={['/register']}>
        <AuthProvider>
          <Routes>
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/" element={<p>Welcome home</p>} />
          </Routes>
        </AuthProvider>
      </MemoryRouter>,
    )

    await user.type(await screen.findByLabelText('Email'), 'new@example.com')
    await user.type(
      screen.getByLabelText('Password'),
      'a long enough passphrase',
    )
    await user.type(screen.getByLabelText('Invite code (optional)'), 'quiet')
    await user.click(screen.getByRole('button', { name: 'Create account' }))

    await waitFor(() => {
      expect(register).toHaveBeenCalledWith({
        email: 'new@example.com',
        password: 'a long enough passphrase',
        invite_code: 'quiet',
      })
    })
    expect(await screen.findByText('Welcome home')).toBeInTheDocument()
  })

  it('rejects a short password before sending it', async () => {
    const user = userEvent.setup()
    vi.spyOn(api, 'getAccount').mockRejectedValue(
      new ApiError(401, 'Please sign in to continue.'),
    )
    const register = vi.spyOn(api, 'register').mockResolvedValue(account)

    render(
      <MemoryRouter initialEntries={['/register']}>
        <AuthProvider>
          <Routes>
            <Route path="/register" element={<RegisterPage />} />
          </Routes>
        </AuthProvider>
      </MemoryRouter>,
    )

    await user.type(await screen.findByLabelText('Email'), 'new@example.com')
    await user.type(screen.getByLabelText('Password'), 'too short')
    await user.click(screen.getByRole('button', { name: 'Create account' }))

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Password must be at least 12 characters.',
    )
    expect(register).not.toHaveBeenCalled()
  })

  it('signs out from the account page', async () => {
    const user = userEvent.setup()
    vi.spyOn(api, 'getAccount').mockResolvedValue(account)
    const logout = vi.spyOn(api, 'logout').mockResolvedValue()

    render(
      <MemoryRouter initialEntries={['/account']}>
        <AuthProvider>
          <Routes>
            <Route path="/account" element={<AccountPage />} />
            <Route path="/login" element={<p>Sign in screen</p>} />
          </Routes>
        </AuthProvider>
      </MemoryRouter>,
    )

    expect(await screen.findByText('owner@example.com')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'JSON bundle' })).toHaveAttribute(
      'href',
      '/api/export/json',
    )
    expect(screen.getByRole('link', { name: 'Ideas CSV' })).toHaveAttribute(
      'href',
      '/api/export/csv/ideas',
    )

    await user.click(screen.getByRole('button', { name: 'Sign out' }))

    await waitFor(() => {
      expect(logout).toHaveBeenCalledOnce()
    })
    expect(await screen.findByText('Sign in screen')).toBeInTheDocument()
  })
})
