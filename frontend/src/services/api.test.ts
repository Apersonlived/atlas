import { afterEach, describe, expect, it, vi } from 'vitest'
import { api, ApiError, errorMessage } from './api'

function mockFetch(response: Response | Error) {
  const fetchMock = vi.fn<typeof fetch>()
  if (response instanceof Error) {
    fetchMock.mockRejectedValue(response)
  } else {
    fetchMock.mockResolvedValue(response)
  }
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('api client', () => {
  it('builds project filter query strings and includes credentials', async () => {
    const fetchMock = mockFetch(jsonResponse([]))

    await api.listProjects({ status: 'Active', sort: 'target_date' })

    expect(fetchMock).toHaveBeenCalledOnce()
    const [url, init] = fetchMock.mock.calls[0]
    expect(url).toBe('/api/projects?status=Active&sort=target_date')
    expect(init?.credentials).toBe('include')
  })

  it('sends JSON bodies for task updates', async () => {
    const fetchMock = mockFetch(
      jsonResponse({
        id: 1,
        title: 'Ship it',
        status: 'Completed',
      }),
    )

    await api.updateTask(1, { status: 'Completed' })

    const [url, init] = fetchMock.mock.calls[0]
    expect(url).toBe('/api/tasks/1')
    expect(init?.method).toBe('PATCH')
    expect(new Headers(init?.headers).get('Content-Type')).toBe(
      'application/json',
    )
    expect(init?.body).toBe(JSON.stringify({ status: 'Completed' }))
  })

  it('returns undefined for 204 responses', async () => {
    mockFetch(new Response(null, { status: 204 }))

    await expect(api.deleteTask(9)).resolves.toBeUndefined()
  })

  it('surfaces string error details', async () => {
    mockFetch(jsonResponse({ detail: 'Task not found.' }, 404))

    const error = await api.deleteTask(9).catch((cause: unknown) => cause)

    expect(error).toBeInstanceOf(ApiError)
    expect((error as ApiError).status).toBe(404)
    expect(errorMessage(error)).toBe('Task not found.')
  })

  it('gives validation errors a readable message', async () => {
    mockFetch(
      jsonResponse(
        { detail: [{ loc: ['body', 'title'], msg: 'Field required' }] },
        422,
      ),
    )

    const error = await api.createTask({ title: '' }).catch(
      (cause: unknown) => cause,
    )

    expect(errorMessage(error)).toBe('Please check the highlighted fields.')
  })

  it('falls back to a status message for non-JSON errors', async () => {
    mockFetch(new Response('gateway error', { status: 502 }))

    const error = await api.listTasks().catch((cause: unknown) => cause)

    expect(errorMessage(error)).toBe('That request failed (502). Try again.')
  })

  it('explains an unreachable backend', async () => {
    mockFetch(new TypeError('Failed to fetch'))

    const error = await api.listTasks().catch((cause: unknown) => cause)

    expect(errorMessage(error)).toBe(
      'Could not reach the server. Check that ATLAS is running.',
    )
  })

  it('posts credentials and includes the session cookie for auth calls', async () => {
    const fetchMock = mockFetch(
      jsonResponse({
        id: 1,
        email: 'owner@example.com',
        created_at: '2026-12-16T10:00:00Z',
      }),
    )

    await api.login({ email: 'owner@example.com', password: 'a passphrase' })

    const [url, init] = fetchMock.mock.calls[0]
    expect(url).toBe('/api/auth/login')
    expect(init?.method).toBe('POST')
    expect(init?.credentials).toBe('include')
    expect(init?.body).toBe(
      JSON.stringify({
        email: 'owner@example.com',
        password: 'a passphrase',
      }),
    )
  })

  it('builds export download URLs for the current account', () => {
    expect(api.exportJsonUrl()).toBe('/api/export/json')
    expect(api.exportCsvUrl('daily-plan-items')).toBe(
      '/api/export/csv/daily-plan-items',
    )
  })

  it('sends the confirmation credentials when deleting an account', async () => {
    const fetchMock = mockFetch(new Response(null, { status: 204 }))

    await api.deleteAccount({
      email: 'owner@example.com',
      password: 'correct horse battery',
    })

    const [url, init] = fetchMock.mock.calls[0]
    expect(url).toBe('/api/auth/account')
    expect(init?.method).toBe('DELETE')
    expect(init?.body).toBe(
      JSON.stringify({
        email: 'owner@example.com',
        password: 'correct horse battery',
      }),
    )
  })

  it('signals unauthorized responses so the app can return to sign in', async () => {
    mockFetch(jsonResponse({ detail: 'Please sign in to continue.' }, 401))
    const listener = vi.fn()
    window.addEventListener('atlas:unauthorized', listener)

    await api.getAccount().catch(() => undefined)

    expect(listener).toHaveBeenCalledOnce()
    window.removeEventListener('atlas:unauthorized', listener)
  })
})
