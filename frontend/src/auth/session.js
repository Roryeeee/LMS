// The access token lives only in memory. The refresh token is an httpOnly cookie the browser sends to /api/auth/.
import axios from 'axios'

const bare = axios.create({ baseURL: '/api' }) // no interceptors: used for auth calls themselves
let token = null
let expiresAt = 0
let inflight = null
const listeners = new Set()

export const authApi = bare
export const getToken = () => token
export const needsRefresh = () => !!token && Date.now() > expiresAt - 30_000
export const onSession = (fn) => { listeners.add(fn); return () => listeners.delete(fn) }

export function setSession(data) {
  token = data.access_token
  expiresAt = Date.now() + data.expires_in * 1000
  listeners.forEach((fn) => fn(data.user))
}

export function clearSession() {
  token = null
  expiresAt = 0
  listeners.forEach((fn) => fn(null))
}

/** Single-flight: concurrent callers share one refresh request (the cookie rotates on every call). */
export function refreshSession() {
  inflight ??= bare.post('/auth/refresh/')
    .then((r) => { setSession(r.data); return r.data.user })
    .catch((e) => { clearSession(); throw e })
    .finally(() => { inflight = null })
  return inflight
}
