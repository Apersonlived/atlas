import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { TaskForm } from './TaskForm'
import { api } from '../services/api'
import { makeProject, makeTask } from '../test/fixtures'

afterEach(() => {
  vi.restoreAllMocks()
})

describe('TaskForm', () => {
  it('requires a title before saving', async () => {
    const user = userEvent.setup()
    const createTask = vi.spyOn(api, 'createTask')
    render(
      <TaskForm
        projects={[makeProject()]}
        onSaved={vi.fn()}
        onCancel={vi.fn()}
      />,
    )

    await user.click(screen.getByRole('button', { name: 'Create task' }))

    expect(screen.getByRole('alert')).toHaveTextContent(
      'Give the task a title.',
    )
    expect(createTask).not.toHaveBeenCalled()
  })

  it('validates the estimate as a positive whole number', async () => {
    const user = userEvent.setup()
    render(
      <TaskForm projects={[]} onSaved={vi.fn()} onCancel={vi.fn()} />,
    )

    await user.type(screen.getByLabelText('Title'), 'Plan the week')
    await user.type(screen.getByLabelText('Estimate (minutes)'), '1.5')
    await user.click(screen.getByRole('button', { name: 'Create task' }))

    expect(screen.getByRole('alert')).toHaveTextContent(
      'Use a whole number of minutes.',
    )
  })

  it('saves a trimmed task with its project and estimate', async () => {
    const user = userEvent.setup()
    const project = makeProject()
    const onSaved = vi.fn()
    const createTask = vi
      .spyOn(api, 'createTask')
      .mockResolvedValue(makeTask({ title: 'Plan the week' }))

    render(
      <TaskForm
        projects={[project]}
        onSaved={onSaved}
        onCancel={vi.fn()}
      />,
    )

    await user.type(screen.getByLabelText('Title'), '  Plan the week  ')
    await user.selectOptions(screen.getByLabelText('Project'), '1')
    await user.selectOptions(screen.getByLabelText('Priority'), 'High')
    await user.type(screen.getByLabelText('Estimate (minutes)'), '45')
    await user.click(screen.getByRole('button', { name: 'Create task' }))

    expect(createTask).toHaveBeenCalledWith({
      title: 'Plan the week',
      description: null,
      status: 'Todo',
      priority: 'High',
      project_id: 1,
      parent_task_id: null,
      due_date: null,
      estimated_minutes: 45,
    })
    expect(onSaved).toHaveBeenCalledOnce()
  })

  it('inherits the project when a parent task is chosen', async () => {
    const user = userEvent.setup()
    const project = makeProject({ id: 3, title: 'Website refresh' })
    const parent = makeTask({ id: 9, title: 'Rewrite the copy', project_id: 3 })
    const createTask = vi
      .spyOn(api, 'createTask')
      .mockResolvedValue(makeTask({ title: 'Draft the hero', parent_task_id: 9 }))

    render(
      <TaskForm
        projects={[project]}
        tasks={[parent]}
        onSaved={vi.fn()}
        onCancel={vi.fn()}
      />,
    )

    await user.type(screen.getByLabelText('Title'), 'Draft the hero')
    await user.selectOptions(screen.getByLabelText('Parent task'), '9')
    await user.click(screen.getByRole('button', { name: 'Create task' }))

    expect(createTask).toHaveBeenCalledWith({
      title: 'Draft the hero',
      description: null,
      status: 'Todo',
      priority: 'Medium',
      project_id: 3,
      parent_task_id: 9,
      due_date: null,
      estimated_minutes: null,
    })
    expect(screen.getByLabelText('Project')).toBeDisabled()
  })

  it('keeps the form open and shows a server error', async () => {
    const user = userEvent.setup()
    vi.spyOn(api, 'createTask').mockRejectedValue(
      new Error('Project not found for this account.'),
    )

    render(
      <TaskForm
        projects={[makeProject()]}
        onSaved={vi.fn()}
        onCancel={vi.fn()}
      />,
    )

    await user.type(screen.getByLabelText('Title'), 'Write notes')
    await user.click(screen.getByRole('button', { name: 'Create task' }))

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Project not found for this account.',
    )
    expect(screen.getByRole('button', { name: 'Create task' })).toBeEnabled()
  })
})
