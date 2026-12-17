import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { api, ApiError } from '../services/api'
import {
  makePlan,
  makePlanItem,
  makeReflection,
} from '../test/fixtures'
import type { Reflection, WeeklySummary } from '../types/models'
import {
  addDays,
  localDateString,
  startOfWeek,
} from '../utils/format'
import { ReflectPage } from './ReflectPage'

afterEach(() => {
  vi.restoreAllMocks()
})

function renderReflect() {
  return render(
    <MemoryRouter initialEntries={['/reflect']}>
      <ReflectPage />
    </MemoryRouter>,
  )
}

describe('ReflectPage daily reflection', () => {
  it('validates, saves, and deletes a daily reflection with unfinished tasks', async () => {
    const user = userEvent.setup()
    const today = localDateString()
    let saved: Reflection | null = null

    const getReflection = vi
      .spyOn(api, 'getReflection')
      .mockImplementation(async () => {
        if (!saved) {
          throw new ApiError(404, 'Reflection not found.')
        }
        return saved
      })
    vi.spyOn(api, 'getPlan').mockResolvedValue(
      makePlan({
        plan_date: today,
        items: [
          makePlanItem({
            id: 1,
            task_id: 1,
            task_title: 'Unfinished task',
            planned_minutes: 30,
            task_status: 'In Progress',
          }),
          makePlanItem({
            id: 2,
            task_id: 2,
            task_title: 'Completed task',
            planned_minutes: 20,
            is_mit: true,
            task_status: 'Completed',
          }),
        ],
      }),
    )
    const save = vi
      .spyOn(api, 'saveReflection')
      .mockImplementation(async (date, payload) => {
        saved = makeReflection({
          id: 4,
          reflection_date: date,
          completed_work: payload.completed_work ?? null,
          blockers: payload.blockers ?? null,
          distractions: payload.distractions ?? null,
          notes: payload.notes ?? null,
          updated_at: '2026-12-17T18:30:00Z',
        })
        return saved
      })
    const remove = vi.spyOn(api, 'deleteReflection').mockImplementation(
      async () => {
        saved = null
      },
    )

    renderReflect()

    const unfinished = await screen.findByRole('region', {
      name: 'Unfinished tasks',
    })
    expect(within(unfinished).getByText('Unfinished task')).toBeInTheDocument()
    expect(
      within(unfinished).queryByText('Completed task'),
    ).not.toBeInTheDocument()
    expect(screen.getByLabelText('Day')).toHaveAttribute('max', today)

    await user.click(screen.getByRole('button', { name: 'Save reflection' }))
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Add at least one reflection note before saving.',
    )
    expect(save).not.toHaveBeenCalled()

    await user.type(
      screen.getByLabelText('Completed work'),
      '  Finished the draft  ',
    )
    await user.type(screen.getByLabelText('Blockers'), 'Waiting on review')
    await user.click(screen.getByRole('button', { name: 'Save reflection' }))

    await waitFor(() => {
      expect(save).toHaveBeenCalledWith(today, {
        completed_work: 'Finished the draft',
        blockers: 'Waiting on review',
        distractions: null,
        notes: null,
      })
    })
    expect(await screen.findByText('Reflection saved.')).toBeInTheDocument()
    expect(
      await screen.findByRole('button', { name: 'Update reflection' }),
    ).toBeInTheDocument()
    expect(screen.getByLabelText('Completed work')).toHaveValue(
      'Finished the draft',
    )
    expect(getReflection).toHaveBeenCalledTimes(2)

    await user.click(
      screen.getByRole('button', { name: 'Delete reflection' }),
    )
    const dialog = await screen.findByRole('dialog')
    await user.click(
      within(dialog).getByRole('button', { name: 'Delete reflection' }),
    )

    await waitFor(() => {
      expect(remove).toHaveBeenCalledWith(today)
    })
    expect(await screen.findByText('Reflection deleted.')).toBeInTheDocument()
    expect(
      await screen.findByRole('button', { name: 'Save reflection' }),
    ).toBeInTheDocument()
  })
})

describe('ReflectPage weekly review', () => {
  it('shows deterministic insights, recurring obstacles, and task time', async () => {
    const user = userEvent.setup()
    const today = localDateString()
    const weekStart = startOfWeek(today)
    const previousWeek = addDays(weekStart, -7)
    const summary: WeeklySummary = {
      week_start: weekStart,
      week_end: addDays(weekStart, 6),
      focus: {
        completed_sessions: 2,
        abandoned_sessions: 1,
        planned_minutes: 40,
        actual_minutes: 60,
        interruptions_total: 3,
        interruptions_by_category: {
          internal: 1,
          external: 1,
          break: 1,
          other: 0,
        },
      },
      tasks: {
        tasks_completed: 1,
        days_planned: 1,
        rest_days: 1,
        planned_items: 2,
        unfinished_items: 1,
        mits_planned: 1,
        mits_kept: 1,
      },
      reflections_count: 2,
      recurring_obstacles: {
        blockers: [{ text: 'Waiting on feedback', count: 2 }],
        distractions: [{ text: 'Phone pings', count: 2 }],
      },
      task_time: [
        {
          task_id: 1,
          task_title: 'Draft report',
          session_count: 2,
          planned_minutes: 40,
          actual_minutes: 60,
          interruption_count: 2,
        },
      ],
      insights: [
        'Across 2 planned sessions, focus averaged 30 min against 20 min planned.',
        'Recurring blocker: "Waiting on feedback" appeared in 2 reflections.',
      ],
    }

    const weekly = vi
      .spyOn(api, 'getWeeklySummary')
      .mockResolvedValue(summary)

    renderReflect()

    await user.click(
      screen.getByRole('button', { name: 'Weekly review' }),
    )

    expect(
      await screen.findByRole('heading', { name: 'What the week shows' }),
    ).toBeInTheDocument()
    expect(
      screen.getByText(
        'Across 2 planned sessions, focus averaged 30 min against 20 min planned.',
      ),
    ).toBeInTheDocument()
    expect(
      screen.getByText(
        'Recurring blocker: "Waiting on feedback" appeared in 2 reflections.',
      ),
    ).toBeInTheDocument()
    expect(screen.getByText('Waiting on feedback')).toBeInTheDocument()
    expect(screen.getByText('Phone pings')).toBeInTheDocument()
    expect(screen.getAllByText('2 days')).toHaveLength(2)
    expect(screen.getByText('Draft report')).toBeInTheDocument()
    expect(
      screen.getByText(/2 sessions · 40m planned · 2 interruptions/),
    ).toBeInTheDocument()

    const nextWeek = screen.getByRole('button', { name: 'Next week' })
    expect(nextWeek).toBeDisabled()
    expect(weekly).toHaveBeenCalledWith(weekStart)

    await user.click(screen.getByRole('button', { name: 'Previous week' }))
    await waitFor(() => {
      expect(weekly).toHaveBeenLastCalledWith(previousWeek)
    })
  })

  it('uses the account week start preference in navigation', async () => {
    const user = userEvent.setup()
    const today = localDateString()
    const sundayWeekStart = startOfWeek(today, 6)
    vi.spyOn(api, 'getCommitmentSettings').mockResolvedValue({
      active_project_limit: 3,
      daily_capacity_minutes: 180,
      momentum_enabled: false,
      timezone: 'UTC',
      week_start: 6,
    })
    const weekly = vi.spyOn(api, 'getWeeklySummary').mockResolvedValue({
      week_start: sundayWeekStart,
      week_end: addDays(sundayWeekStart, 6),
      focus: {
        completed_sessions: 0,
        abandoned_sessions: 0,
        planned_minutes: 0,
        actual_minutes: 0,
        interruptions_total: 0,
        interruptions_by_category: {
          internal: 0,
          external: 0,
          break: 0,
          other: 0,
        },
      },
      tasks: {
        tasks_completed: 0,
        days_planned: 0,
        rest_days: 0,
        planned_items: 0,
        unfinished_items: 0,
        mits_planned: 0,
        mits_kept: 0,
      },
      reflections_count: 0,
      recurring_obstacles: { blockers: [], distractions: [] },
      task_time: [],
      insights: ['No focus sessions were completed this week.'],
    })

    renderReflect()
    await user.click(screen.getByRole('button', { name: 'Weekly review' }))

    await waitFor(() => {
      expect(weekly).toHaveBeenLastCalledWith(sundayWeekStart)
    })
  })
})
