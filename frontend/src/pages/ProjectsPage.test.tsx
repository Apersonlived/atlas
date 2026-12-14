import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { ProjectsPage } from './ProjectsPage'
import { api } from '../services/api'
import { makeProject } from '../test/fixtures'

afterEach(() => {
  vi.restoreAllMocks()
})

describe('ProjectsPage', () => {
  it('explains that deleting a project keeps its tasks', async () => {
    const user = userEvent.setup()
    vi.spyOn(api, 'listProjects').mockResolvedValue([
      makeProject({ id: 4, title: 'Website refresh', task_count: 2 }),
    ])
    const deleteProject = vi.spyOn(api, 'deleteProject').mockResolvedValue()

    render(
      <MemoryRouter>
        <ProjectsPage />
      </MemoryRouter>,
    )

    expect(await screen.findByText('Website refresh')).toBeInTheDocument()

    await user.click(
      screen.getByRole('button', { name: 'Actions for Website refresh' }),
    )
    await user.click(screen.getByRole('menuitem', { name: 'Delete project' }))

    const dialog = await screen.findByRole('dialog')
    expect(dialog).toHaveTextContent(
      'Its 2 tasks will become standalone tasks. Nothing else is deleted.',
    )

    await user.click(
      within(dialog).getByRole('button', { name: 'Delete project' }),
    )

    await waitFor(() => {
      expect(deleteProject).toHaveBeenCalledWith(4)
    })
  })

  it('validates a project title before saving', async () => {
    const user = userEvent.setup()
    vi.spyOn(api, 'listProjects').mockResolvedValue([])

    render(
      <MemoryRouter>
        <ProjectsPage />
      </MemoryRouter>,
    )

    const newProjectButtons = await screen.findAllByRole('button', {
      name: 'New project',
    })
    await user.click(newProjectButtons[0])
    const dialog = await screen.findByRole('dialog')
    await user.click(
      within(dialog).getByRole('button', { name: 'Create project' }),
    )

    expect(within(dialog).getByRole('alert')).toHaveTextContent(
      'Give the project a title.',
    )
  })
})
