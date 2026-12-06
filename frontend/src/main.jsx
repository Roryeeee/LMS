import React from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { MotionConfig } from 'motion/react'
import '@fontsource-variable/newsreader'
import '@fontsource-variable/inter'
import '@fontsource/ibm-plex-mono/400.css'
import './styles/tokens.css'
import './styles/base.css'
import './styles/layout.css'
import './styles/components.css'
import './styles/auth.css'
import './styles/app.css'
import { AuthProvider } from './auth'
import { applyTheme, getTheme } from './theme'
import { ToastProvider } from './components/Toast'
import App from './App'

applyTheme(getTheme())
const qc = new QueryClient({ defaultOptions: { queries: { staleTime: 30_000, retry: 1 } } })

createRoot(document.getElementById('root')).render(
  <MotionConfig reducedMotion="user">
    <QueryClientProvider client={qc}>
      <AuthProvider>
        <ToastProvider>
          <BrowserRouter><App /></BrowserRouter>
        </ToastProvider>
      </AuthProvider>
    </QueryClientProvider>
  </MotionConfig>)
