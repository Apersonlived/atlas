import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { TasksPage } from './TasksPage'
import { makeProject, makeTask } from '../test/fixtures'
import type { Project, Task } from '../types/models'
import { localDateString } from '../utils/format'

function shiftDate(days: number): string {
  const date = new Date()
  date.setDate(date.getDate() + days)
  return localDateString(date)
}

function installFetch(tasks: Task[], projects: Project[] = []) {
  const fetchMock = vi.fn<typeof fetch>(async (input, init) => {
    const url = String(input)
    if (url.includes('/tasks') && init?.method === 'PATCH') {
      return new Response(JSON.stringify({ ...tasks[0], status: 'Completed' }), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      })
    }
    if (url.includes('/tasks')) {
      return new Response(JSON.stringify(tasks), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      })
    }
    if (url.includes('/projects')) {
      return new Response(JSON.stringify(projects), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      })
    }
    return new Response('not found', { status: 404 })
  })
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('TasksPage', () => {
  it('groups open tasks by urgency and collapses completed tasks', async () => {
    installFetch(
      [
        makeTask({ id: 1, title: 'Overdue task', due_date: shiftDate(-2) }),
        makeTask({ id: 2, title: 'Today task', due_date: shiftDate(0) }),
        makeTask({ id: 3, title: 'Soon task', due_date: shiftDate(3) }),
        makeTask({ id: 4, title: 'Someday task' }),
        makeTask({
          id: 5,
          title: 'Finished task',
          status: 'Completed',
          completed_at: '2026-12-01T09:00:00Z',
        }),
      ],
      [makeProject()],
    )

    render(
      <MemoryRouter>
        <TasksPage />
      </MemoryRouter>,
    )

    expect(await screen.findByText('Overdue task')).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'Overdue' })).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'Today' })).toBeInTheDocument()
    expect(
      screen.getByRole('heading', { name: 'Next 7 days' }),
    ).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'No date' })).toBeInTheDocument()
    expect(screen.queryByText('Finished task')).not.toBeInTheDocument()

    await userEvent.click(
      screen.getByRole('button', { name: /Completed \(1\)/ }),
    )

    expect(screen.getByText('Finished task')).toBeInTheDocument()
  })

  it('searches task titles locally', async () => {
    const user = userEvent.setup()
    installFetch(
      [
        makeTask({ id: 1, title: 'Write notes' }),
        makeTask({ id: 2, title: 'Read a chapter' }),
      ],
      [],
    )

    render(
      <MemoryRouter>
        <TasksPage />
      </MemoryRouter>,
    )

    expect(await screen.findByText('Write notes')).toBeInTheDocument()
    await user.type(screen.getByRole('searchbox', { name: 'Search tasks' }), 'chapter')

    expect(screen.queryByText('Write notes')).not.toBeInTheDocument()
    expect(screen.getByText('Read a chapter')).toBeInTheDocument()
  })

  it('expands task actions and opens the edit form', async () => {
    const user = userEvent.setup()
    installFetch(
      [
        makeTask({
          id: 9,
          title: 'Edit me',
          description: 'Original details',
        }),
      ],
      [],
    )

    render(
      <MemoryRouter>
        <TasksPage />
      </MemoryRouter>,
    )

    expect(await screen.findByText('Edit me')).toBeInTheDocument()
    const toggle = screen.getByRole('button', {
      name: 'Actions for Edit me',
    })
    expect(toggle).toHaveAttribute('aria-expanded', 'false')

    await user.click(toggle)

    expect(toggle).toHaveAttribute('aria-expanded', 'true')
    const actions = screen.getByRole('group', {
      name: 'Actions for Edit me',
    })
    expect(
      within(actions).getByRole('button', { name: 'Edit task' }),
    ).toBeVisible()
    expect(
      within(actions).getByRole('button', { name: 'Add subtask' }),
    ).toBeVisible()
    expect(
      within(actions).getByRole('button', { name: 'Delete task' }),
    ).toBeVisible()

    await user.click(
      within(actions).getByRole('button', { name: 'Edit task' }),
    )

    const dialog = await screen.findByRole('dialog', { name: 'Edit task' })
    expect(within(dialog).getByLabelText('Title')).toHaveValue('Edit me')
    expect(within(dialog).getByLabelText('Description')).toHaveValue(
      'Original details',
    )
    expect(
      screen.queryByRole('group', { name: 'Actions for Edit me' }),
    ).not.toBeInTheDocument()
  })

  it('marks a task complete and reloads the list', async () => {
    const user = userEvent.setup()
    const fetchMock = installFetch([
      makeTask({ id: 7, title: 'Send the update' }),
    ])

    render(
      <MemoryRouter>
        <TasksPage />
      </MemoryRouter>,
    )

    const row = (await screen.findByText('Send the update')).closest('.task-row')
    expect(row).not.toBeNull()
    await user.click(
      within(row as HTMLElement).getByRole('checkbox', {
        name: 'Mark "Send the update" as complete',
      }),
    )

    await waitFor(() => {
      const patchCall = fetchMock.mock.calls.find(
        ([, init]) => init?.method === 'PATCH',
      )
      expect(patchCall).toBeDefined()
      expect(String(patchCall?.[0])).toBe(
        '/api/tasks/7',
      )
      expect(patchCall?.[1]?.body).toBe(
        JSON.stringify({ status: 'Completed' }),
      )
    })
  })
})
