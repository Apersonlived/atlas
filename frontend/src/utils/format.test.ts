import { describe, expect, it } from 'vitest'
import { startOfWeek } from './format'

describe('startOfWeek', () => {
  it('defaults to a Monday week start', () => {
    expect(startOfWeek('2026-12-17')).toBe('2026-12-14')
    expect(startOfWeek('2026-12-13')).toBe('2026-12-07')
  })

  it('honors preferred week start days', () => {
    expect(startOfWeek('2026-12-17', 6)).toBe('2026-12-13')
    expect(startOfWeek('2026-01-07', 6)).toBe('2026-01-04')
    expect(startOfWeek('2026-01-05', 0)).toBe('2026-01-05')
  })
})
