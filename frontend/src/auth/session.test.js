import { beforeEach, describe, expect, it, vi } from 'vitest'

const post = vi.fn()
vi.mock('axios', () => ({ default: { create: () => ({ post }) } }))

let s
beforeEach(async () => {
  vi.resetModules()
  post.mockReset()
  s = await import('./session')
})

const ok = (token = 't1') => ({ data: { access_token: token, expires_in: 300, user: { id: 1 } } })

describe('session', () => {
  it('shares one refresh request between concurrent callers', async () => {
    post.mockResolvedValue(ok())
    const [a, b] = await Promise.all([s.refreshSession(), s.refreshSession()])
    expect(post).toHaveBeenCalledTimes(1)
    expect(a).toEqual(b)
    expect(s.getToken()).toBe('t1')
  })

  it('can refresh again after the first one settles', async () => {
    post.mockResolvedValueOnce(ok('t1')).mockResolvedValueOnce(ok('t2'))
    await s.refreshSession()
    await s.refreshSession()
    expect(post).toHaveBeenCalledTimes(2)
    expect(s.getToken()).toBe('t2')
  })

  it('clears the session and notifies listeners when refresh fails', async () => {
    const seen = []
    s.onSession((u) => seen.push(u))
    s.setSession(ok().data)
    post.mockRejectedValue(new Error('401'))
    await expect(s.refreshSession()).rejects.toThrow()
    expect(s.getToken()).toBeNull()
    expect(seen).toEqual([{ id: 1 }, null])
  })

  it('asks for a refresh only within 30s of expiry', () => {
    vi.useFakeTimers()
    s.setSession({ access_token: 't', expires_in: 300, user: {} })
    expect(s.needsRefresh()).toBe(false)
    vi.advanceTimersByTime(271_000)
    expect(s.needsRefresh()).toBe(true)
    vi.useRealTimers()
  })
})
