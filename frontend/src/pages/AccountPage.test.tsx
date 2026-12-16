import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { AuthProvider } from '../auth/AuthProvider'
import { AccountPage } from './AccountPage'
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

function renderAccount() {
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
}

describe('Account deletion', () => {
  it('requires the typed email and password before deleting', async () => {
    const user = userEvent.setup()
    vi.spyOn(api, 'getAccount').mockResolvedValue(account)
    const deleteAccount = vi.spyOn(api, 'deleteAccount').mockResolvedValue()
    vi.spyOn(api, 'logout').mockResolvedValue()

    renderAccount()

    await user.click(
      await screen.findByRole('button', { name: 'Delete account' }),
    )
    const dialog = await screen.findByRole('dialog')
    const confirm = within(dialog).getByRole('button', {
      name: 'Delete account permanently',
    })

    await user.click(confirm)
    expect(await within(dialog).findByRole('alert')).toHaveTextContent(
      'Type owner@example.com to confirm.',
    )
    expect(deleteAccount).not.toHaveBeenCalled()

    await user.type(
      within(dialog).getByLabelText('Type your email to confirm'),
      'owner@example.com',
    )
    await user.click(confirm)
    expect(await within(dialog).findByRole('alert')).toHaveTextContent(
      'Enter your password to confirm.',
    )
    expect(deleteAccount).not.toHaveBeenCalled()

    await user.type(
      within(dialog).getByLabelText('Password'),
      'correct horse battery',
    )
    await user.click(confirm)

    await waitFor(() => {
      expect(deleteAccount).toHaveBeenCalledWith({
        email: 'owner@example.com',
        password: 'correct horse battery',
      })
    })
    expect(await screen.findByText('Sign in screen')).toBeInTheDocument()
  })

  it('shows a clear message when the password is rejected', async () => {
    const user = userEvent.setup()
    vi.spyOn(api, 'getAccount').mockResolvedValue(account)
    vi.spyOn(api, 'deleteAccount').mockRejectedValue(
      new ApiError(400, 'That password is not correct.'),
    )

    renderAccount()

    await user.click(
      await screen.findByRole('button', { name: 'Delete account' }),
    )
    const dialog = await screen.findByRole('dialog')
    await user.type(
      within(dialog).getByLabelText('Type your email to confirm'),
      'owner@example.com',
    )
    await user.type(within(dialog).getByLabelText('Password'), 'wrong one')
    await user.click(
      within(dialog).getByRole('button', {
        name: 'Delete account permanently',
      }),
    )

    expect(await within(dialog).findByRole('alert')).toHaveTextContent(
      'That password is not correct.',
    )
  })
})
