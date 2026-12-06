// @vitest-environment jsdom
import { afterEach, beforeAll, describe, expect, it, vi } from 'vitest'
import { cleanup, render, screen } from '@testing-library/react'
import { MemoryRouter, useLocation } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'

let auth = { isAuthed: false, hasRole: () => false, isLibrarian: false, user: null }
vi.mock('./auth', () => ({
  useAuth: () => auth,
  api: { get: () => new Promise(() => {}), post: () => new Promise(() => {}) },
  errMsg: (e) => String(e),
  authApi: { post: () => new Promise(() => {}) },
}))
// Pages are not under test here: stub them so the test checks routing and lazy loading only.
vi.mock('./pages/auth/Login', () => ({ default: () => <h1>Login page</h1> }))
vi.mock('./app/AppShell', async () => {
  const { Outlet } = await import('react-router-dom')
  return { default: () => <div data-testid="shell"><Outlet /></div> }
})
vi.mock('./app/pages/Home', () => ({ default: () => <h1>Home</h1> }))
vi.mock('./app/pages/Desk', () => ({ default: () => <h1>Desk</h1> }))
vi.mock('./app/pages/Loans', () => ({ default: () => <h1>Loans</h1> }))
vi.mock('./pages/Catalog', () => ({ default: () => <h1>Public catalog</h1> }))
vi.mock('./components/Layout', async () => {
  const { Outlet } = await import('react-router-dom')
  return { default: () => <Outlet /> }
})

import App from './App'

const Where = () => { const l = useLocation(); return <div data-testid="where">{l.pathname + l.search}</div> }
const renderAt = (path) => render(
  <QueryClientProvider client={new QueryClient()}>
    <MemoryRouter initialEntries={[path]}><App /><Where /></MemoryRouter>
  </QueryClientProvider>)

beforeAll(() => { globalThis.IntersectionObserver ??= class { observe() {} unobserve() {} disconnect() {} } })
afterEach(cleanup)

describe('routing', () => {
  it('shows the public catalog without signing in', async () => {
    renderAt('/')
    expect(await screen.findByText('Public catalog')).toBeTruthy()
  })

  it('sends a signed-out visitor from /app to login and remembers where they were going', async () => {
    renderAt('/app/loans?tab=past')
    expect(await screen.findByText('Login page')).toBeTruthy()
    expect(screen.getByTestId('where').textContent).toBe('/login?next=%2Fapp%2Floans%3Ftab%3Dpast')
  })

  it('lets a member into the lazy-loaded member page', async () => {
    auth = { isAuthed: true, hasRole: (r) => r === 'member', isLibrarian: false, user: { id: 1 } }
    renderAt('/app/loans')
    expect(await screen.findByText('Loans')).toBeTruthy()
  })

  it('keeps a member out of staff pages', async () => {
    auth = { isAuthed: true, hasRole: (r) => r === 'member', isLibrarian: false, user: { id: 1 } }
    renderAt('/app/desk')
    expect(await screen.findByText('Home')).toBeTruthy()
    expect(screen.getByTestId('where').textContent).toBe('/app')
  })

  it('lets a librarian into the desk', async () => {
    auth = { isAuthed: true, hasRole: (r) => r === 'librarian', isLibrarian: true, user: { id: 2 } }
    renderAt('/app/desk')
    expect(await screen.findByText('Desk')).toBeTruthy()
  })
})
