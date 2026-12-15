import { render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { PlanHistoryPage } from './PlanHistoryPage'
import { makePlan, makePlanItem } from '../test/fixtures'
import type { Plan, PlanSummary } from '../types/models'

const summary: PlanSummary = {
  plan_date: '2026-12-14',
  is_rest_day: false,
  task_count: 2,
  planned_minutes: 90,
  mit_title: 'Ship the draft',
  mit_completed: true,
  outcome_state: 'kept',
}

function installFetch(plan: Plan | null) {
  const fetchMock = vi.fn<typeof fetch>(async (input) => {
    const url = String(input)
    if (!plan) {
      return new Response(JSON.stringify({ detail: 'Plan not found' }), {
        status: 404,
        headers: { 'Content-Type': 'application/json' },
      })
    }
    if (url.endsWith('/summary')) {
      return new Response(JSON.stringify(summary), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      })
    }
    return new Response(JSON.stringify(plan), {
      status: 200,
      headers: { 'Content-Type': 'application/json' },
    })
  })
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

function renderHistory(date = '2026-12-14') {
  return render(
    <MemoryRouter initialEntries={[`/plan/${date}`]}>
      <Routes>
        <Route path="/plan/:date" element={<PlanHistoryPage />} />
      </Routes>
    </MemoryRouter>,
  )
}

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('PlanHistoryPage', () => {
  it('shows a past plan as read-only history with its most important task', async () => {
    installFetch(
      makePlan({
        plan_date: '2026-12-14',
        read_only: true,
        items: [
          makePlanItem({
            id: 1,
            task_id: 1,
            task_title: 'Ship the draft',
            planned_minutes: 60,
            is_mit: true,
            task_status: 'Completed',
          }),
          makePlanItem({
            id: 2,
            task_id: 2,
            task_title: 'Tidy the notes',
            planned_minutes: 30,
          }),
        ],
      }),
    )

    renderHistory()

    expect(await screen.findByText('A day from your history')).toBeInTheDocument()
    expect(screen.getByText(/Past plans are read-only/)).toBeInTheDocument()
    // The most important task shows in its own card and again in the list.
    expect(screen.getAllByText('Ship the draft')).toHaveLength(2)
    expect(screen.getByText('Tidy the notes')).toBeInTheDocument()
    expect(screen.getAllByText('Most important')).toHaveLength(2)
    expect(screen.getByText('Done')).toBeInTheDocument()
    expect(
      screen.queryByRole('link', { name: 'Open Today' }),
    ).not.toBeInTheDocument()
  })

  it('explains that no plan exists for a date without one', async () => {
    installFetch(null)

    renderHistory('2026-12-10')

    expect(
      await screen.findByText(/No plan was made for/),
    ).toBeInTheDocument()
    expect(
      screen.getByRole('link', { name: 'Back to overview' }),
    ).toBeInTheDocument()
  })
})
