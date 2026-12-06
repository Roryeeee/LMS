import { Link, useLocation } from 'react-router-dom'
import { motion } from 'motion/react'
import { useAuth } from '../auth'
import { pad } from '../format'
import { useStats } from '../hooks'
import { EASE, Tilt } from '../motion'
import { toggleTheme } from '../theme'
import { useDialog } from '../useDialog'
import Token from './Token'

const roman = ['I', 'II', 'III', 'IV', 'V', 'VI']

/** Full-screen editorial menu for the public shell. */
export default function SiteMenu({ onClose: closeMenu, onSignOut }) {
  // Unlock scrolling the moment the menu starts closing, not when its exit animation ends.
  const onClose = () => { document.body.style.overflow = ''; closeMenu() }
  const ref = useDialog(onClose)
  const { isAuthed } = useAuth()
  const { pathname, hash } = useLocation()
  const stats = useStats().data

  const links = [
    { to: '/', label: 'Catalogue', here: pathname === '/' && !hash },
    { to: '/#search', label: 'Search the shelves' },
    { to: '/#borrowing', label: 'How borrowing works' },
    { to: '/#questions', label: 'Questions' },
    isAuthed ? { to: '/app', label: 'Open the app' } : { to: '/login', label: 'Sign in' },
    isAuthed ? { to: '/app/reservations', label: 'My reservations' } : { to: '/register', label: 'Become a member' },
  ]
  return (
    <motion.div ref={ref} className="site-menu band--dark" role="dialog" aria-modal="true" aria-label="Menu"
      initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0, pointerEvents: 'none' }} transition={{ duration: 0.3, ease: EASE }}>
      <div className="wrap site-menu-top">
        <Link to="/" className="wordmark" onClick={onClose}>Ichangu Narayan Library</Link>
        <button className="btn ghost no-arrow" onClick={onClose}>Close</button>
      </div>
      <div className="wrap site-menu-body">
        <nav aria-label="Main">
          <ol>
            {links.map((l, i) => (
              <motion.li key={l.to} initial={{ opacity: 0, y: 28 }} animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.08 + i * 0.06, duration: 0.6, ease: EASE }}>
                <Link to={l.to} onClick={onClose} className={l.here ? 'here' : undefined} aria-current={l.here ? 'page' : undefined}>
                  <span className="mono">{roman[i]}</span>{l.label}
                </Link>
              </motion.li>
            ))}
          </ol>
        </nav>
        <motion.aside className="site-menu-side" initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.35, duration: 0.6 }}>
          <Tilt><Token number={stats ? pad(stats.titles) : '000'} label="TITLES" size={220} /></Tilt>
          <dl className="mono">
            <div><dt>Titles</dt><dd>{stats?.titles ?? '—'}</dd></div>
            <div><dt>On the shelf</dt><dd>{stats?.available ?? '—'}</dd></div>
          </dl>
          <div className="site-menu-actions">
            <button className="btn ghost no-arrow" onClick={toggleTheme}>Light / dark</button>
            {isAuthed && <button className="btn ghost no-arrow" onClick={onSignOut}>Log out</button>}
          </div>
        </motion.aside>
      </div>
      <div className="wrap site-menu-foot mono"><span>© MMXXVI Ichangu Narayan Library</span><span>Borrowed, not kept.</span></div>
    </motion.div>
  )
}
