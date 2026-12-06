import axios from 'axios'
import { getToken, needsRefresh, refreshSession } from './session'

export const api = axios.create({ baseURL: '/api' })

api.interceptors.request.use(async (cfg) => {
  if (getToken()) {
    if (needsRefresh()) await refreshSession().catch(() => {})
    if (getToken()) cfg.headers.Authorization = `Bearer ${getToken()}`
  }
  return cfg
})

api.interceptors.response.use((r) => r, async (error) => {
  const { config, response } = error
  if (response?.status === 401 && config && !config._retried && getToken()) {
    config._retried = true
    try {
      await refreshSession()
      config.headers.Authorization = `Bearer ${getToken()}`
      return api(config)
    } catch { /* session is gone: AuthProvider sees user = null and routes to /login */ }
  }
  return Promise.reject(error)
})
