import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { api } from '../services/api'
import type {
  CalendarFeedStatus,
  CalendarUpcoming,
} from '../types/models'
import { CalendarPage } from './CalendarPage'

afterEach(() => {
  vi.restoreAllMocks()
})

function renderCalendar() {
  return render(
    <MemoryRouter initialEntries={['/calendar']}>
      <CalendarPage />
    </MemoryRouter>,
  )
}

const inactiveFeed: CalendarFeedStatus = {
  active: false,
  url: null,
  token_created_at: null,
}

const activeFeed: CalendarFeedStatus = {
  active: true,
  url: 'https://atlas.test/api/calendar/feed/TOKEN-ONE.ics',
  token_created_at: '2026-12-17T09:00:00Z',
}

const upcoming: CalendarUpcoming = {
  from_date: '2026-12-17',
  to_date: '2026-12-23',
  days: [
    {
      date: '2026-12-17',
      events: [
        {
          kind: 'due',
          title: 'Due today item',
          lines: ['Status: Todo'],
        },
        {
          kind: 'plan',
          title: 'Daily plan',
          lines: ['MIT: Due today item (25 min)'],
        },
      ],
    },
  ],
}

describe('CalendarPage', () => {
  it('previews upcoming events, toggles include options, and exports .ics', async () => {
    const user = userEvent.setup()
    const getUpcoming = vi
      .spyOn(api, 'getCalendarUpcoming')
      .mockResolvedValue(upcoming)
    vi.spyOn(api, 'getCalendarFeed').mockResolvedValue(inactiveFeed)

    renderCalendar()

    expect(await screen.findByText('Due today item')).toBeInTheDocument()
    expect(screen.getByText('Daily plan')).toBeInTheDocument()
    expect(screen.getByText('MIT: Due today item (25 min)')).toBeInTheDocument()
    expect(getUpcoming).toHaveBeenCalledWith({
      include_due: true,
      include_planned: true,
    })

    const exportLink = screen.getByRole('link', { name: 'Download .ics' })
    expect(exportLink.getAttribute('href')).toContain('include_due=true')
    expect(exportLink.getAttribute('href')).toContain('include_planned=true')

    await user.click(screen.getByLabelText('Planned days'))

    await waitFor(() => {
      expect(getUpcoming).toHaveBeenLastCalledWith({
        include_due: true,
        include_planned: false,
      })
    })
    expect(exportLink.getAttribute('href')).toContain('include_planned=false')

    await user.click(screen.getByLabelText('Due dates'))
    await waitFor(() => {
      expect(getUpcoming).toHaveBeenLastCalledWith({
        include_due: false,
        include_planned: false,
      })
    })
  })

  it('shows an empty state when nothing is ahead', async () => {
    vi.spyOn(api, 'getCalendarUpcoming').mockResolvedValue({
      from_date: '2026-12-17',
      to_date: '2026-12-23',
      days: [],
    })
    vi.spyOn(api, 'getCalendarFeed').mockResolvedValue(inactiveFeed)

    renderCalendar()

    expect(
      await screen.findByText('Nothing due or planned in the next 7 days.'),
    ).toBeInTheDocument()
  })

  it('creates, masks, reveals, rotates, and turns off the feed link', async () => {
    const user = userEvent.setup()
    let feed: CalendarFeedStatus = inactiveFeed
    vi.spyOn(api, 'getCalendarUpcoming').mockResolvedValue(upcoming)
    vi.spyOn(api, 'getCalendarFeed').mockImplementation(async () => feed)
    const createFeed = vi
      .spyOn(api, 'createCalendarFeed')
      .mockImplementation(async () => {
        feed = activeFeed
        return feed
      })
    const rotateFeed = vi
      .spyOn(api, 'rotateCalendarFeed')
      .mockImplementation(async () => {
        feed = {
          ...activeFeed,
          url: 'https://atlas.test/api/calendar/feed/TOKEN-TWO.ics',
        }
        return feed
      })
    const revokeFeed = vi
      .spyOn(api, 'revokeCalendarFeed')
      .mockImplementation(async () => {
        feed = inactiveFeed
      })

    renderCalendar()

    const createButton = await screen.findByRole('button', {
      name: 'Create calendar feed',
    })
    expect(
      screen.getByText(/Anyone with this link can see your calendar/),
    ).toBeInTheDocument()

    await user.click(createButton)

    await waitFor(() => {
      expect(createFeed).toHaveBeenCalledOnce()
    })
    const feedRegion = screen.getByRole('region', { name: 'Calendar feed' })
    await waitFor(() => {
      expect(
        within(feedRegion).getByLabelText('Calendar feed URL'),
      ).toHaveTextContent('••••••••')
    })
    expect(
      within(feedRegion).queryByText(/TOKEN-ONE/),
    ).not.toBeInTheDocument()

    await user.click(
      within(feedRegion).getByRole('button', { name: 'Reveal' }),
    )
    expect(
      within(feedRegion).getByLabelText('Calendar feed URL'),
    ).toHaveTextContent(activeFeed.url ?? '')

    await user.click(
      within(feedRegion).getByRole('button', { name: 'Rotate token' }),
    )
    const rotateDialog = await screen.findByRole('dialog')
    await user.click(
      within(rotateDialog).getByRole('button', { name: 'Rotate token' }),
    )
    await waitFor(() => {
      expect(rotateFeed).toHaveBeenCalledOnce()
    })
    expect(
      within(feedRegion).queryByText(/TOKEN-TWO/),
    ).not.toBeInTheDocument()
    expect(
      within(feedRegion).getByLabelText('Calendar feed URL'),
    ).toHaveTextContent('••••••••')

    await user.click(
      within(feedRegion).getByRole('button', { name: 'Turn off feed' }),
    )
    const revokeDialog = await screen.findByRole('dialog')
    await user.click(
      within(revokeDialog).getByRole('button', { name: 'Turn off feed' }),
    )
    await waitFor(() => {
      expect(revokeFeed).toHaveBeenCalledOnce()
    })
    expect(
      await screen.findByRole('button', { name: 'Create calendar feed' }),
    ).toBeInTheDocument()
  })

  it('copies the feed URL to the clipboard', async () => {
    const user = userEvent.setup()
    const writeText = vi.fn().mockResolvedValue(undefined)
    Object.defineProperty(navigator, 'clipboard', {
      value: { writeText },
      configurable: true,
    })
    vi.spyOn(api, 'getCalendarUpcoming').mockResolvedValue(upcoming)
    vi.spyOn(api, 'getCalendarFeed').mockResolvedValue(activeFeed)

    renderCalendar()

    const copy = await screen.findByRole('button', { name: 'Copy' })
    await user.click(copy)

    expect(writeText).toHaveBeenCalledWith(activeFeed.url)
    expect(await screen.findByText('Feed link copied.')).toBeInTheDocument()
    Object.defineProperty(navigator, 'clipboard', {
      value: undefined,
      configurable: true,
    })
  })
})
