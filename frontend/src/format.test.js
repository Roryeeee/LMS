import { describe, expect, it } from 'vitest'
import { dueLabel, money, pad, roman } from './format'

const inDays = (n) => new Date(Date.now() + n * 86_400_000 + 3_600_000).toISOString()

describe('format', () => {
  it('formats rupees with Indian grouping', () => {
    expect(money(1250)).toBe('Rs 1,250.00')
    expect(money(null)).toBe('Rs 0.00')
  })
  it('writes roman numerals', () => {
    expect([1, 4, 9, 14, 40, 1994].map(roman)).toEqual(['I', 'IV', 'IX', 'XIV', 'XL', 'MCMXCIV'])
  })
  it('pads numbers', () => expect(pad(7)).toBe('007'))
  it('labels loans by how close they are to due', () => {
    expect(dueLabel({ returned_at: '2026-01-01', due_date: inDays(-5) })).toBe('Returned')
    expect(dueLabel({ due_date: inDays(3) })).toBe('3 days left')
    expect(dueLabel({ due_date: inDays(1) })).toBe('1 day left')
    expect(dueLabel({ status: 'overdue', due_date: inDays(-2) })).toBe('2 days late')
  })
})
