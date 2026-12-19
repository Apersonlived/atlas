import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { FocusProvider } from '../focus/FocusProvider'
import { api } from '../services/api'
import { makeFocusSession } from '../test/fixtures'
import { FocusOverlayPage } from './FocusOverlayPage'

const desktop = {
  showOverlay: vi.fn(),
  hideOverlay: vi.fn(),
  openMain: vi.fn(),
  setFocusActive: vi.fn(),
}

beforeEach(() => {
  window.atlasDesktop = desktop
})

afterEach(() => {
  delete window.atlasDesktop
  vi.restoreAllMocks()
  desktop.showOverlay.mockReset()
  desktop.hideOverlay.mockReset()
  desktop.openMain.mockReset()
  desktop.setFocusActive.mockReset()
})

function renderOverlay() {
  return render(
    <FocusProvider>
      <FocusOverlayPage />
    </FocusProvider>,
  )
}

describe('FocusOverlayPage', () => {
  it('shows an always-on-top countdown and controls the session', async () => {
    const user = userEvent.setup()
    const active = makeFocusSession({
      planned_minutes: 25,
      elapsed_seconds: 600,
      remaining_seconds: 900,
      overtime_seconds: 0,
    })
    const paused = makeFocusSession({
      ...active,
      status: 'paused',
      paused_at: '2026-12-17T09:10:00Z',
    })

    vi.spyOn(api, 'getActiveFocusSession').mockResolvedValue(active)
    const pause = vi.spyOn(api, 'pauseFocusSession').mockResolvedValue(paused)

    renderOverlay()

    expect(
      await screen.findByLabelText('Time remaining 15:00'),
    ).toHaveTextContent('15:00')
    expect(screen.getByText('Fix the hero layout')).toBeInTheDocument()
    await waitFor(() => {
      expect(desktop.showOverlay).toHaveBeenCalledTimes(1)
      expect(desktop.setFocusActive).toHaveBeenLastCalledWith(true)
    })

    await user.click(
      screen.getByRole('button', { name: 'Pause focus session' }),
    )
    await waitFor(() => {
      expect(pause).toHaveBeenCalledWith(1)
    })
    expect(
      await screen.findByRole('button', { name: 'Resume focus session' }),
    ).toBeInTheDocument()
    expect(screen.getByText('Paused')).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Open app' }))
    expect(desktop.openMain).toHaveBeenCalledTimes(1)
    await user.click(
      screen.getByRole('button', { name: 'Hide focus timer' }),
    )
    expect(desktop.hideOverlay).toHaveBeenCalledTimes(1)
  })

  it('tracks extra time and finishes after confirmation', async () => {
    const user = userEvent.setup()
    const active = makeFocusSession({
      planned_minutes: 25,
      elapsed_seconds: 1560,
      remaining_seconds: 0,
      overtime_seconds: 60,
    })
    const finished = makeFocusSession({
      ...active,
      status: 'completed',
      ended_at: '2026-12-17T09:26:00Z',
      actual_seconds: 1560,
    })

    vi.spyOn(api, 'getActiveFocusSession').mockResolvedValue(active)
    const finish = vi
      .spyOn(api, 'finishFocusSession')
      .mockResolvedValue(finished)

    renderOverlay()

    expect(await screen.findByLabelText('Extra time 01:00')).toHaveTextContent(
      '+01:00',
    )
    expect(screen.getByText('Extra time')).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Finish' }))
    expect(screen.getByText('Finish session?')).toBeInTheDocument()
    expect(finish).not.toHaveBeenCalled()

    await user.click(screen.getByRole('button', { name: 'Keep going' }))
    expect(screen.queryByText('Finish session?')).not.toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Finish' }))
    await user.click(screen.getByRole('button', { name: 'Finish' }))

    await waitFor(() => {
      expect(finish).toHaveBeenCalledWith(1, undefined)
    })
    await waitFor(() => {
      expect(desktop.hideOverlay).toHaveBeenCalled()
    })
    expect(desktop.setFocusActive).toHaveBeenLastCalledWith(false)
  })

  it('shows an idle state when opened without an active session', async () => {
    vi.spyOn(api, 'getActiveFocusSession').mockResolvedValue(null)

    renderOverlay()

    expect(
      await screen.findByText('No active focus session.'),
    ).toBeInTheDocument()
    expect(desktop.showOverlay).not.toHaveBeenCalled()
    expect(desktop.hideOverlay).not.toHaveBeenCalled()
  })
})
