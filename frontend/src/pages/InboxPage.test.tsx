import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { InboxPage } from './InboxPage'
import { api } from '../services/api'
import type { Idea } from '../types/models'

function makeIdea(overrides: Partial<Idea> = {}): Idea {
  return {
    id: 1,
    title: 'Learn letterpress',
    note: null,
    status: 'parked',
    project_id: null,
    created_at: '2026-12-16T10:00:00Z',
    updated_at: '2026-12-16T10:00:00Z',
    ...overrides,
  }
}

afterEach(() => {
  vi.restoreAllMocks()
})

describe('InboxPage', () => {
  it('captures an idea with a title and optional note', async () => {
    const user = userEvent.setup()
    vi.spyOn(api, 'listIdeas').mockResolvedValue([])
    const createIdea = vi.spyOn(api, 'createIdea').mockResolvedValue(
      makeIdea({ title: 'Build a tiny shelf' }),
    )

    render(
      <MemoryRouter>
        <InboxPage />
      </MemoryRouter>,
    )

    await user.type(await screen.findByLabelText('Idea'), '  Build a tiny shelf  ')
    await user.type(screen.getByLabelText('Note (optional)'), 'Oak offcut')
    await user.click(screen.getByRole('button', { name: 'Capture idea' }))

    await waitFor(() => {
      expect(createIdea).toHaveBeenCalledWith({
        title: 'Build a tiny shelf',
        note: 'Oak offcut',
      })
    })
    expect(screen.getByLabelText('Idea')).toHaveValue('')
  })

  it('promotes a parked idea with Planned as the default status', async () => {
    const user = userEvent.setup()
    const idea = makeIdea()
    vi.spyOn(api, 'listIdeas').mockResolvedValue([idea])
    const promoteIdea = vi
      .spyOn(api, 'promoteIdea')
      .mockResolvedValue(makeIdea({ status: 'promoted', project_id: 9 }))

    render(
      <MemoryRouter>
        <InboxPage />
      </MemoryRouter>,
    )

    expect(await screen.findByText('Learn letterpress')).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Promote' }))
    const dialog = await screen.findByRole('dialog')
    expect(within(dialog).getByLabelText('Status')).toHaveValue('Planned')

    await user.click(
      within(dialog).getByRole('button', { name: 'Create project' }),
    )

    await waitFor(() => {
      expect(promoteIdea).toHaveBeenCalledWith(idea.id, {
        status: 'Planned',
        priority: 'Medium',
      })
    })
    expect(await screen.findByRole('status')).toHaveTextContent(
      'Created a project from "Learn letterpress".',
    )
  })

  it('discards without deleting and keeps the idea in history', async () => {
    const user = userEvent.setup()
    const idea = makeIdea()
    vi.spyOn(api, 'listIdeas').mockResolvedValue([idea])
    const discardIdea = vi
      .spyOn(api, 'discardIdea')
      .mockResolvedValue(makeIdea({ status: 'discarded' }))

    render(
      <MemoryRouter>
        <InboxPage />
      </MemoryRouter>,
    )

    await user.click(await screen.findByRole('button', { name: 'Discard' }))

    await waitFor(() => {
      expect(discardIdea).toHaveBeenCalledWith(idea.id)
    })
    expect(await screen.findByRole('status')).toHaveTextContent(
      'moved to History',
    )
  })

  it('purges a history entry only after confirmation', async () => {
    const user = userEvent.setup()
    const idea = makeIdea({ id: 3, status: 'discarded', title: 'Old spark' })
    vi.spyOn(api, 'listIdeas').mockResolvedValue([idea])
    const deleteIdea = vi.spyOn(api, 'deleteIdea').mockResolvedValue()

    render(
      <MemoryRouter>
        <InboxPage />
      </MemoryRouter>,
    )

    await user.click(
      await screen.findByRole('button', { name: 'History (1)' }),
    )
    await user.click(
      await screen.findByRole('button', { name: 'Delete permanently' }),
    )

    const dialog = await screen.findByRole('dialog')
    expect(dialog).toHaveTextContent('This cannot be undone.')

    await user.click(
      within(dialog).getByRole('button', { name: 'Delete permanently' }),
    )

    await waitFor(() => {
      expect(deleteIdea).toHaveBeenCalledWith(idea.id)
    })
    expect(await screen.findByRole('status')).toHaveTextContent(
      'Idea permanently deleted.',
    )
  })

  it('links a promoted idea to its project', async () => {
    const user = userEvent.setup()
    vi.spyOn(api, 'listIdeas').mockResolvedValue([
      makeIdea({ status: 'promoted', project_id: 4, title: 'Market stall' }),
    ])

    render(
      <MemoryRouter>
        <InboxPage />
      </MemoryRouter>,
    )

    await user.click(
      await screen.findByRole('button', { name: 'History (1)' }),
    )

    const projectLink = await screen.findByRole('link', {
      name: 'Open project',
    })
    expect(projectLink).toHaveAttribute('href', '/projects/4')
  })
})
