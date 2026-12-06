import { describe, expect, it } from 'vitest'
import { errMsg } from './errors'

const resp = (data) => ({ response: { data } })

describe('errMsg', () => {
  it('reports a network failure when there is no response', () => {
    expect(errMsg(new Error('x'))).toMatch(/Could not reach the server/)
  })
  it('uses the DRF detail field', () => expect(errMsg(resp({ detail: 'Nope.' }))).toBe('Nope.'))
  it('joins field errors into one readable sentence', () => {
    expect(errMsg(resp({ new_password: ['Too short.', 'Too common.'], email: 'Bad.' })))
      .toBe('New password: Too short. Too common. · Email: Bad.')
  })
  it('falls back for empty or string bodies', () => {
    expect(errMsg(resp('<html>'), 'Fallback')).toBe('Fallback')
    expect(errMsg(resp(null), 'Fallback')).toBe('Fallback')
  })
})
