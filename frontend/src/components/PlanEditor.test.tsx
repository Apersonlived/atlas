import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { PlanEditor } from './PlanEditor'
import { makePlan, makePlanItem, makeTask } from '../test/fixtures'

function renderEditor(overrides: {
  plan?: ReturnType<typeof makePlan> | null
  tasks?: ReturnType<typeof makeTask>[]
} = {}) {
  const onSave = vi.fn().mockResolvedValue(undefined)
  const onToggleTask = vi.fn().mockResolvedValue(undefined)
  const onCarryForward = vi.fn().mockResolvedValue(undefined)

  render(
    <PlanEditor
      plan={
        overrides.plan === undefined
          ? makePlan({
              items: [
                makePlanItem({ id: 1, task_id: 1, is_mit: true }),
                makePlanItem({
                  id: 2,
                  task_id: 2,
                  task_title: 'Write the update',
                  planned_minutes: 45,
                }),
              ],
            })
          : overrides.plan
      }
      tasks={
        overrides.tasks ?? [
          makeTask({ id: 1, title: 'Fix the hero layout' }),
          makeTask({
            id: 2,
            title: 'Write the update',
            effective_estimated_minutes: 45,
          }),
        ]
      }
      projectNames={new Map([[3, 'Website refresh']])}
      capacityMinutes={180}
      carryCandidates={[]}
      onSave={onSave}
      onToggleTask={onToggleTask}
      onCarryForward={onCarryForward}
    />,
  )

  return { onSave, onToggleTask, onCarryForward }
}

describe('PlanEditor', () => {
  it('saves the draft with minutes and the most important task', async () => {
    const user = userEvent.setup()
    const { onSave } = renderEditor()

    await user.click(screen.getByRole('button', { name: 'Save plan' }))

    expect(onSave).toHaveBeenCalledWith({
      is_rest_day: false,
      items: [
        { task_id: 1, planned_minutes: 30, is_mit: true },
        { task_id: 2, planned_minutes: 45, is_mit: false },
      ],
    })
  })

  it('keeps exactly one most important task', async () => {
    const user = userEvent.setup()
    const { onSave } = renderEditor()

    await user.click(
      screen.getByRole('button', {
        name: 'Make "Write the update" the most important task',
      }),
    )
    await user.click(screen.getByRole('button', { name: 'Save plan' }))

    expect(onSave).toHaveBeenCalledWith({
      is_rest_day: false,
      items: [
        { task_id: 1, planned_minutes: 30, is_mit: false },
        { task_id: 2, planned_minutes: 45, is_mit: true },
      ],
    })
  })

  it('saves a rest day with no items', async () => {
    const user = userEvent.setup()
    const { onSave } = renderEditor()

    await user.click(screen.getByRole('button', { name: 'Take a rest day' }))
    await user.click(screen.getByRole('button', { name: 'Save plan' }))

    expect(onSave).toHaveBeenCalledWith({
      is_rest_day: true,
      items: [],
    })
  })

  it('completes a task through the plan row', async () => {
    const user = userEvent.setup()
    const { onToggleTask } = renderEditor()

    await user.click(
      screen.getByRole('checkbox', {
        name: 'Mark "Write the update" as complete',
      }),
    )

    expect(onToggleTask).toHaveBeenCalledWith(2, true)
  })

  it('adds a task from the picker to the draft', async () => {
    const user = userEvent.setup()
    const { onSave } = renderEditor({
      plan: null,
      tasks: [
        makeTask({ id: 4, title: 'Call the dentist' }),
        makeTask({ id: 5, title: 'Draft the email' }),
      ],
    })

    await user.selectOptions(
      screen.getByLabelText('Add a task to today’s plan'),
      '5',
    )
    await user.click(screen.getByRole('button', { name: 'Add' }))
    await user.click(screen.getByRole('button', { name: 'Save today’s plan' }))

    expect(onSave).toHaveBeenCalledWith({
      is_rest_day: false,
      items: [{ task_id: 5, planned_minutes: null, is_mit: false }],
    })
  })
})
