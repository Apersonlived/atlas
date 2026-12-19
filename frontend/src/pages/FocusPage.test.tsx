import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Link, MemoryRouter, Route, Routes } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { FloatingTimer } from '../components/FloatingTimer'
import { FocusProvider } from '../focus/FocusProvider'
import { api } from '../services/api'
import {
  makeFocusInterruption,
  makeFocusSession,
  makeTask,
} from '../test/fixtures'
import { FocusPage } from './FocusPage'

afterEach(() => {
  vi.restoreAllMocks()
})

function renderFocus() {
  return render(
    <MemoryRouter initialEntries={['/focus']}>
      <FocusProvider>
        <Routes>
          <Route
            path="/focus"
            element={
              <>
                <FocusPage />
                <FloatingTimer />
              </>
            }
          />
          <Route path="/tasks" element={<p>Tasks screen</p>} />
          <Route path="/reflect" element={<p>Reflect screen</p>} />
        </Routes>
      </FocusProvider>
    </MemoryRouter>,
  )
}

describe('FocusPage', () => {
  it('starts a task-linked session with an optional planned duration', async () => {
    const user = userEvent.setup()
    vi.spyOn(api, 'getActiveFocusSession').mockResolvedValue(null)
    vi.spyOn(api, 'listTasks').mockResolvedValue([
      makeTask({ id: 5, title: 'Draft chapter' }),
      makeTask({ id: 6, title: 'Done task', status: 'Completed' }),
    ])
    vi.spyOn(api, 'listFocusSessions').mockResolvedValue([])
    const start = vi.spyOn(api, 'startFocusSession').mockResolvedValue(
      makeFocusSession({
        id: 11,
        task_id: 5,
        task_title: 'Draft chapter',
        planned_minutes: 25,
        remaining_seconds: 1500,
      }),
    )

    renderFocus()

    const taskSelect = await screen.findByLabelText('Task')
    expect(
      screen.queryByRole('option', { name: /Done task/ }),
    ).not.toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Start focus' }))
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Choose a task to focus on.',
    )
    expect(start).not.toHaveBeenCalled()

    await user.selectOptions(taskSelect, '5')
    await user.click(screen.getByRole('button', { name: '25m' }))
    await user.click(screen.getByRole('button', { name: 'Start focus' }))

    await waitFor(() => {
      expect(start).toHaveBeenCalledWith({
        task_id: 5,
        planned_minutes: 25,
      })
    })

    const panel = await screen.findByRole('region', {
      name: 'Active focus session',
    })
    expect(within(panel).getByText('Now focusing')).toBeInTheDocument()
    expect(
      within(panel).getByRole('heading', { name: 'Draft chapter' }),
    ).toBeInTheDocument()
    expect(within(panel).getByLabelText('Time remaining 25:00')).toHaveTextContent(
      '25:00',
    )
    expect(
      within(panel).getByText('25m planned · 00:00 elapsed'),
    ).toBeInTheDocument()
    expect(
      within(
        screen.getByRole('complementary', { name: 'Focus timer' }),
      ).getByText(/25:00 left/),
    ).toBeInTheDocument()
    expect(screen.getByRole('complementary', { name: 'Focus timer' })).toBeInTheDocument()
  })

  it('pauses, resumes, logs an interruption, and finishes with a summary', async () => {
    const user = userEvent.setup()
    const active = makeFocusSession({
      elapsed_seconds: 600,
      remaining_seconds: 900,
    })
    const paused = makeFocusSession({
      ...active,
      status: 'paused',
      paused_at: '2026-12-17T09:10:00Z',
      elapsed_seconds: 600,
      remaining_seconds: 900,
    })
    const resumed = makeFocusSession({
      ...active,
      elapsed_seconds: 600,
      remaining_seconds: 900,
    })
    const finished = makeFocusSession({
      ...active,
      status: 'completed',
      ended_at: '2026-12-17T09:25:00Z',
      actual_seconds: 600,
      closing_note: 'Done for now',
    })

    vi.spyOn(api, 'getActiveFocusSession').mockResolvedValue(active)
    vi.spyOn(api, 'listTasks').mockResolvedValue([])
    vi.spyOn(api, 'listFocusSessions').mockResolvedValue([])
    const pause = vi.spyOn(api, 'pauseFocusSession').mockResolvedValue(paused)
    const resume = vi.spyOn(api, 'resumeFocusSession').mockResolvedValue(resumed)
    const interruption = vi
      .spyOn(api, 'recordFocusInterruption')
      .mockResolvedValue(
        makeFocusInterruption({
          session_id: 1,
          category: 'external',
          note: 'Phone call',
        }),
      )
    const finish = vi
      .spyOn(api, 'finishFocusSession')
      .mockResolvedValue(finished)

    renderFocus()

    const panel = await screen.findByRole('region', {
      name: 'Active focus session',
    })
    const timer = await screen.findByRole('complementary', {
      name: 'Focus timer',
    })
    expect(within(panel).getByLabelText('Time remaining 15:00')).toHaveTextContent(
      '15:00',
    )
    expect(
      within(panel).getByText('25m planned · 10:00 elapsed'),
    ).toBeInTheDocument()
    expect(within(timer).getByText(/15:00 left/)).toBeInTheDocument()

    await user.click(
      within(panel).getByRole('button', { name: 'Pause session' }),
    )
    await waitFor(() => {
      expect(pause).toHaveBeenCalledWith(1)
    })
    expect(
      await within(panel).findByRole('button', { name: 'Resume session' }),
    ).toBeInTheDocument()
    expect(within(timer).getByText(/Paused/)).toBeInTheDocument()

    // The floating timer drives the same server-persisted session.
    await user.click(
      within(timer).getByRole('button', { name: 'Resume focus session' }),
    )
    await waitFor(() => {
      expect(resume).toHaveBeenCalledWith(1)
    })
    expect(
      await within(panel).findByRole('button', { name: 'Pause session' }),
    ).toBeInTheDocument()

    await user.selectOptions(
      within(panel).getByLabelText('Interruption type'),
      'external',
    )
    await user.type(
      within(panel).getByLabelText('Note (optional)'),
      'Phone call',
    )
    await user.click(
      within(panel).getByRole('button', { name: 'Log interruption' }),
    )

    await waitFor(() => {
      expect(interruption).toHaveBeenCalledWith(1, {
        category: 'external',
        note: 'Phone call',
      })
    })
    const list = within(panel).getByRole('list')
    expect(within(list).getByText('External interruption')).toBeInTheDocument()
    expect(within(list).getByText('Phone call')).toBeInTheDocument()

    await user.click(
      within(panel).getByRole('button', { name: 'Finish session' }),
    )
    const dialog = await screen.findByRole('dialog')
    await user.type(
      within(dialog).getByLabelText('Closing note (optional)'),
      'Done for now',
    )
    await user.click(
      within(dialog).getByRole('button', { name: 'Complete session' }),
    )

    await waitFor(() => {
      expect(finish).toHaveBeenCalledWith(1, 'Done for now')
    })

    const summary = await screen.findByRole('region', {
      name: 'Session summary',
    })
    expect(within(summary).getByText('Session complete')).toBeInTheDocument()
    expect(summary).toHaveTextContent('Planned')
    expect(summary).toHaveTextContent('25m')
    expect(summary).toHaveTextContent('Actual focus')
    expect(summary).toHaveTextContent('10m')
    expect(summary).toHaveTextContent('Done for now')
    await waitFor(() => {
      expect(
        screen.queryByRole('region', { name: 'Active focus session' }),
      ).not.toBeInTheDocument()
    })
    expect(
      screen.queryByRole('complementary', { name: 'Focus timer' }),
    ).not.toBeInTheDocument()
  })

  it('abandons a session after confirmation and keeps its actual time', async () => {
    const user = userEvent.setup()
    const active = makeFocusSession({ elapsed_seconds: 120 })
    const abandoned = makeFocusSession({
      ...active,
      status: 'abandoned',
      ended_at: '2026-12-17T09:02:00Z',
      actual_seconds: 120,
    })

    vi.spyOn(api, 'getActiveFocusSession').mockResolvedValue(active)
    vi.spyOn(api, 'listTasks').mockResolvedValue([])
    vi.spyOn(api, 'listFocusSessions').mockResolvedValue([])
    const abandon = vi
      .spyOn(api, 'abandonFocusSession')
      .mockResolvedValue(abandoned)

    renderFocus()

    const panel = await screen.findByRole('region', {
      name: 'Active focus session',
    })
    await user.click(within(panel).getByRole('button', { name: 'Abandon' }))
    const dialog = await screen.findByRole('dialog')
    await user.click(
      within(dialog).getByRole('button', { name: 'Abandon session' }),
    )

    await waitFor(() => {
      expect(abandon).toHaveBeenCalledWith(1, undefined)
    })
    const summary = await screen.findByRole('region', {
      name: 'Session summary',
    })
    expect(within(summary).getByText('Session ended')).toBeInTheDocument()
    expect(within(summary).getByText('Abandoned')).toBeInTheDocument()
    expect(summary).toHaveTextContent('2m')
  })
})

describe('FloatingTimer', () => {
  it('stays visible across navigation and controls the active session', async () => {
    const user = userEvent.setup()
    const active = makeFocusSession({ elapsed_seconds: 60 })
    const paused = makeFocusSession({
      ...active,
      status: 'paused',
      paused_at: '2026-12-17T09:01:00Z',
      elapsed_seconds: 60,
    })

    vi.spyOn(api, 'getActiveFocusSession').mockResolvedValue(active)
    const pause = vi.spyOn(api, 'pauseFocusSession').mockResolvedValue(paused)

    render(
      <MemoryRouter initialEntries={['/tasks']}>
        <FocusProvider>
          <Routes>
            <Route
              path="/tasks"
              element={<Link to="/focus">Open focus screen</Link>}
            />
            <Route path="/focus" element={<p>Focus screen</p>} />
          </Routes>
          <FloatingTimer />
        </FocusProvider>
      </MemoryRouter>,
    )

    const timer = await screen.findByRole('complementary', {
      name: 'Focus timer',
    })
    expect(within(timer).getByText('Fix the hero layout')).toBeInTheDocument()
    expect(within(timer).getByText(/24:00 left/)).toBeInTheDocument()

    await user.click(
      screen.getByRole('link', { name: 'Open focus screen' }),
    )
    expect(await screen.findByText('Focus screen')).toBeInTheDocument()
    expect(
      screen.getByRole('complementary', { name: 'Focus timer' }),
    ).toBeInTheDocument()

    await user.click(
      within(timer).getByRole('button', { name: 'Pause focus session' }),
    )
    await waitFor(() => {
      expect(pause).toHaveBeenCalledWith(1)
    })
    expect(
      await within(timer).findByRole('button', { name: 'Resume focus session' }),
    ).toBeInTheDocument()
    expect(within(timer).getByText(/Paused/)).toBeInTheDocument()
  })
})

describe('Overtime focus timer', () => {
  it('switches from countdown to extra time and logs overtime on finish', async () => {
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
      remaining_seconds: 0,
      overtime_seconds: 60,
    })

    vi.spyOn(api, 'getActiveFocusSession').mockResolvedValue(active)
    vi.spyOn(api, 'listTasks').mockResolvedValue([])
    vi.spyOn(api, 'listFocusSessions').mockResolvedValue([])
    const finish = vi
      .spyOn(api, 'finishFocusSession')
      .mockResolvedValue(finished)

    renderFocus()

    const panel = await screen.findByRole('region', {
      name: 'Active focus session',
    })
    const timer = screen.getByRole('complementary', { name: 'Focus timer' })

    expect(within(panel).getByLabelText('Extra time 01:00')).toHaveTextContent(
      '+01:00',
    )
    expect(
      within(panel).getByText(
        '25m planned · planned time reached · 26:00 total',
      ),
    ).toBeInTheDocument()
    expect(within(timer).getByText(/\+01:00 extra/)).toBeInTheDocument()

    await user.click(
      within(panel).getByRole('button', { name: 'Finish session' }),
    )
    const dialog = await screen.findByRole('dialog')
    expect(dialog).toHaveTextContent('+1m extra')
    await user.click(
      within(dialog).getByRole('button', { name: 'Complete session' }),
    )

    await waitFor(() => {
      expect(finish).toHaveBeenCalledWith(1, '')
    })

    const summary = await screen.findByRole('region', {
      name: 'Session summary',
    })
    expect(within(summary).getByText('Extra time')).toBeInTheDocument()
    expect(within(summary).getByText('+1m')).toBeInTheDocument()
    expect(within(summary).getByText('26m')).toBeInTheDocument()
  })
})
