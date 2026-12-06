import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { authApi, clearSession, onSession, refreshSession, setSession } from './session'

const Ctx = createContext(null)
export const useAuth = () => useContext(Ctx)

export function AuthProvider({ children }) {
  const qc = useQueryClient()
  const [user, setUser] = useState(null)
  const [ready, setReady] = useState(false)

  useEffect(() => onSession(setUser), [])
  // Restore the session after a reload from the httpOnly refresh cookie.
  useEffect(() => { refreshSession().catch(() => {}).finally(() => setReady(true)) }, [])

  const open = useCallback(async (path, body) => {
    const { data } = await authApi.post(path, body)
    setSession(data)
    return data.user
  }, [])

  const value = useMemo(() => ({
    user,
    roles: user?.roles ?? [],
    isAuthed: !!user,
    isLibrarian: !!user?.roles?.includes('librarian'),
    hasRole: (r) => !!user?.roles?.includes(r),
    login: (email, password) => open('/auth/login/', { email, password }),
    register: (body) => open('/auth/register/', body),
    firstPassword: (body) => open('/auth/first-password/', body),
    refreshUser: () => refreshSession(),
    logout: async () => {
      await authApi.post('/auth/logout/').catch(() => {})
      clearSession()
      qc.clear()
    },
  }), [user, open, qc])

  if (!ready) return <div className="splash"><span className="wordmark">Ichangu Narayan Library</span></div>
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>
}
