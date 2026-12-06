import { useEffect, useState } from 'react'
import { Link, NavLink, useLocation, useNavigate, useOutlet } from 'react-router-dom'
import { AnimatePresence, motion } from 'motion/react'
import { useQuery } from '@tanstack/react-query'
import { api, useAuth } from '../auth'
import { toggleTheme } from '../theme'
import { EASE } from '../motion'
import { crumbsFor, NAV } from './nav'
import GlobalSearch from './GlobalSearch'

export default function AppShell() {
  const { user, isLibrarian, logout } = useAuth()
  const nav = useNavigate()
  const { pathname } = useLocation()
  const outlet = useOutlet()
  const [open, setOpen] = useState(false)
  const groups = NAV[isLibrarian ? 'librarian' : 'member']
  const [group, label] = crumbsFor(groups, pathname)
  const dash = useQuery({ queryKey: ['dashboard'], queryFn: () => api.get('/staff/dashboard/').then((r) => r.data), enabled: isLibrarian, refetchInterval: 60_000 })
  const badges = { overdue: dash.data?.overdue, requests: dash.data?.reservations_pending }

  useEffect(() => { setOpen(false); window.scrollTo({ top: 0 }) }, [pathname])
  const signOut = async () => { await logout(); nav('/login') }

  return (
    <div className="app">
      <a href="#main" className="sr-only">Skip to content</a>
      <aside className={`sidebar${open ? ' open' : ''}`} aria-label="Application">
        <div className="sb-brand"><Link to="/" className="wordmark">Ichangu Narayan Library</Link></div>
        {groups.map((g) => (
          <nav key={g.group} aria-label={g.group}>
            <div className="sb-group mono">{g.group}</div>
            {g.items.map((it) => (
              <NavLink key={it.to} to={it.to} end={it.end} className={({ isActive }) => `sb-link${isActive ? ' active' : ''}`}>
                {it.label}{badges[it.badge] > 0 && <span className="sb-count">{badges[it.badge]}</span>}
              </NavLink>))}
          </nav>))}
        <div className="sb-user">
          <span className="name">{user.name}</span>
          <span className="mono">{isLibrarian ? 'Librarian' : 'Member'} · {user.email}</span>
          <button className="btn quiet no-arrow" onClick={signOut}>Log out</button>
        </div>
      </aside>
      {open && <div className="overlay" style={{ zIndex: 44 }} onClick={() => setOpen(false)} />}

      <div className="app-main">
        <header className="app-top">
          <button className="btn ghost no-arrow app-menu" onClick={() => setOpen(true)} aria-label="Open navigation">Menu</button>
          <div className="crumbs mono" aria-label="Breadcrumb"><span className="hide-md">{group}</span><span className="sep hide-md">/</span><span>{label}</span></div>
          <div className="top-spacer" />
          <GlobalSearch />
          <button className="btn quiet no-arrow" onClick={toggleTheme} aria-label="Toggle light or dark theme">Theme</button>
        </header>
        <main id="main" className="app-content">
          <AnimatePresence mode="wait" initial={false}>
            <motion.div key={pathname} initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }} transition={{ duration: 0.3, ease: EASE }}>
              {outlet}
            </motion.div>
          </AnimatePresence>
        </main>
      </div>
    </div>
  )
}
