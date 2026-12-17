import {
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { api } from '../services/api'
import type {
  CalendarFeedStatus,
  CommitmentSettings,
  NotificationLogEntry,
  NotificationSettings,
} from '../types/models'
import { SettingsPage } from './SettingsPage'

afterEach(() => {
  vi.restoreAllMocks()
})

function renderSettings() {
  return render(
    <MemoryRouter initialEntries={['/settings']}>
      <SettingsPage />
    </MemoryRouter>,
  )
}

const commitment: CommitmentSettings = {
  active_project_limit: 3,
  daily_capacity_minutes: 180,
  momentum_enabled: false,
  timezone: 'UTC',
  week_start: 0,
}

const notifications: NotificationSettings = {
  enabled: false,
  channel: 'ntfy',
  destination: null,
  quiet_hours_enabled: true,
  quiet_start: '22:00:00',
  quiet_end: '07:00:00',
  daily_cap: 5,
  missing_plan_time: '09:00:00',
  mit_not_started_time: '11:00:00',
  due_today_time: '09:00:00',
  close_out_time: '19:00:00',
}

const feed: CalendarFeedStatus = {
  active: false,
  url: null,
  token_created_at: null,
}

const logEntry: NotificationLogEntry = {
  id: 7,
  event_type: 'missing_plan',
  event_key: 'system:missing_plan',
  event_date: '2026-12-17',
  status: 'skipped',
  detail: 'Quiet hours.',
  created_at: '2026-12-17T22:30:00Z',
}

function mockLoads(logs: NotificationLogEntry[] = []) {
  vi.spyOn(api, 'getCommitmentSettings').mockResolvedValue(commitment)
  vi.spyOn(api, 'getNotificationSettings').mockResolvedValue(notifications)
  vi.spyOn(api, 'listNotificationLog').mockResolvedValue(logs)
  vi.spyOn(api, 'getCalendarFeed').mockResolvedValue(feed)
}

describe('SettingsPage', () => {
  it('loads sections and saves planning, momentum, and notification settings', async () => {
    const user = userEvent.setup()
    mockLoads([logEntry])
    const updateCommitment = vi
      .spyOn(api, 'updateCommitmentSettings')
      .mockImplementation(async (payload) => ({
        ...commitment,
        ...payload,
      }))
    const updateNotifications = vi
      .spyOn(api, 'updateNotificationSettings')
      .mockImplementation(async (payload) => ({
        ...notifications,
        ...payload,
      }))
    const sendTest = vi
      .spyOn(api, 'sendTestNotification')
      .mockResolvedValue({
        status: 'sent',
        detail: 'Test notification sent.',
      })

    renderSettings()

    expect(
      await screen.findByRole('heading', { name: 'Planning' }),
    ).toBeInTheDocument()
    expect(
      screen.getByRole('link', { name: 'Notifications' }),
    ).toHaveAttribute('href', '#settings-notifications')
    expect(await screen.findByText('Missing daily plan')).toBeInTheDocument()
    expect(screen.getByText('skipped')).toBeInTheDocument()
    expect(screen.getByText('2026-12-17 · Quiet hours.')).toBeInTheDocument()

    await user.clear(screen.getByLabelText('Daily capacity (minutes)'))
    await user.type(screen.getByLabelText('Daily capacity (minutes)'), '240')
    await user.selectOptions(screen.getByLabelText('Week starts on'), '6')
    await user.click(
      screen.getByRole('button', { name: 'Save planning settings' }),
    )
    await waitFor(() => {
      expect(updateCommitment).toHaveBeenCalledWith({
        daily_capacity_minutes: 240,
        active_project_limit: 3,
        timezone: 'UTC',
        week_start: 6,
      })
    })
    expect(
      await screen.findByText('Planning settings saved.'),
    ).toBeInTheDocument()

    await user.click(screen.getByLabelText('Enable momentum'))
    await user.click(screen.getByRole('button', { name: 'Save momentum' }))
    await waitFor(() => {
      expect(updateCommitment).toHaveBeenLastCalledWith({
        momentum_enabled: true,
      })
    })
    expect(await screen.findByText('Momentum enabled.')).toBeInTheDocument()

    await user.type(screen.getByLabelText('ntfy topic'), 'atlas-topic')
    await user.click(screen.getByLabelText('Enable notifications'))
    await user.clear(screen.getByLabelText('Daily cap'))
    await user.type(screen.getByLabelText('Daily cap'), '8')
    await user.click(
      screen.getByRole('button', { name: 'Save notification settings' }),
    )
    await waitFor(() => {
      expect(updateNotifications).toHaveBeenCalledWith({
        enabled: true,
        channel: 'ntfy',
        destination: 'atlas-topic',
        quiet_hours_enabled: true,
        quiet_start: '22:00:00',
        quiet_end: '07:00:00',
        daily_cap: 8,
        missing_plan_time: '09:00:00',
        mit_not_started_time: '11:00:00',
        due_today_time: '09:00:00',
        close_out_time: '19:00:00',
      })
    })
    expect(
      await screen.findByText('Notification settings saved.'),
    ).toBeInTheDocument()

    await user.click(
      screen.getByRole('button', { name: 'Send test notification' }),
    )
    expect(sendTest).toHaveBeenCalledOnce()
    expect(
      await screen.findByText('Test notification sent.'),
    ).toBeInTheDocument()
  })

  it('validates notification destination and cap before saving', async () => {
    const user = userEvent.setup()
    mockLoads()
    const updateNotifications = vi.spyOn(
      api,
      'updateNotificationSettings',
    )

    renderSettings()

    const enable = await screen.findByLabelText('Enable notifications')
    await user.click(enable)
    await user.click(
      screen.getByRole('button', { name: 'Save notification settings' }),
    )
    expect(
      await screen.findByRole('alert'),
    ).toHaveTextContent('Set a destination before enabling notifications.')
    expect(updateNotifications).not.toHaveBeenCalled()

    await user.type(screen.getByLabelText('ntfy topic'), 'atlas-topic')
    await user.clear(screen.getByLabelText('Daily cap'))
    await user.type(screen.getByLabelText('Daily cap'), '0')
    await user.click(
      screen.getByRole('button', { name: 'Save notification settings' }),
    )
    expect(
      await screen.findByRole('alert'),
    ).toHaveTextContent('Daily cap must be a whole number between 1 and 50.')
    expect(updateNotifications).not.toHaveBeenCalled()
  })

  it('shows server validation errors for planning and notifications', async () => {
    const user = userEvent.setup()
    mockLoads()
    vi.spyOn(api, 'updateCommitmentSettings').mockRejectedValue(
      new Error('Unknown time zone.'),
    )
    vi.spyOn(api, 'updateNotificationSettings').mockRejectedValue(
      new Error('Quiet hours start and end must differ.'),
    )

    renderSettings()

    const timezone = await screen.findByLabelText('Time zone')
    fireEvent.change(timezone, { target: { value: 'Mars/Olympus' } })
    await user.click(
      screen.getByRole('button', { name: 'Save planning settings' }),
    )
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Unknown time zone.',
    )

    await user.type(screen.getByLabelText('ntfy topic'), 'atlas-topic')
    const notificationsRegion = screen.getByRole('region', {
      name: 'Notifications',
    })
    await user.click(
      within(notificationsRegion).getByRole('button', {
        name: 'Save notification settings',
      }),
    )
    expect(
      await within(notificationsRegion).findByRole('alert'),
    ).toHaveTextContent('Quiet hours start and end must differ.')
  })

  it('uses the device time zone and switches channel labels', async () => {
    const user = userEvent.setup()
    mockLoads()

    renderSettings()

    await screen.findByLabelText('Time zone')
    await user.clear(screen.getByLabelText('Time zone'))
    await user.type(screen.getByLabelText('Time zone'), 'Asia/Kolkata')
    expect(screen.getByLabelText('Time zone')).toHaveValue('Asia/Kolkata')

    await user.click(
      screen.getByRole('button', { name: 'Use device time zone' }),
    )
    expect(
      (screen.getByLabelText('Time zone') as HTMLInputElement).value.length,
    ).toBeGreaterThan(0)

    const channel = screen.getByLabelText('Channel')
    await user.selectOptions(channel, 'telegram')
    expect(screen.getByLabelText('Telegram chat ID')).toBeInTheDocument()
    expect(screen.queryByLabelText('ntfy topic')).not.toBeInTheDocument()
  })
})
