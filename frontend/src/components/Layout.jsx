import { useEffect, useRef, useState } from 'react'
import { Link, useLocation, useNavigate, useOutlet } from 'react-router-dom'
import { AnimatePresence, motion } from 'motion/react'
import { useAuth } from '../auth'
import { EASE } from '../motion'
import { Button } from './ui'
import SiteMenu from './SiteMenu'

/** The public, editorial shell: landing page, book pages. The signed-in app has its own shell. */
export default function Layout() {
  const location = useLocation()
  const outlet = useOutlet()
  const nav = useNavigate()
  const { isAuthed, logout } = useAuth()
  const [menu, setMenu] = useState(false)
  const toggler = useRef(null)

  useEffect(() => {
    setMenu(false)
    if (location.hash) {
      const t = setTimeout(() => document.getElementById(location.hash.slice(1))?.scrollIntoView({ behavior: 'smooth' }), 500)
      return () => clearTimeout(t)
    }
    window.scrollTo({ top: 0 })
  }, [location.pathname, location.hash])
  const signOut = async () => { setMenu(false); await logout(); nav('/') }

  return (
    <>
      <a href="#main" className="sr-only">Skip to content</a>
      <header className="site-header">
        <div className="wrap">
          <Link to="/" className="wordmark">Ichangu Narayan Library</Link>
          <div className="header-actions">
            {isAuthed ? <Button to="/app" className="hide-sm">Open the app</Button>
              : <Button to="/register" className="hide-sm">Become a member</Button>}
            <button ref={toggler} className="btn ghost no-arrow" aria-haspopup="dialog" aria-expanded={menu} onClick={() => setMenu(true)}>Menu</button>
          </div>
        </div>
      </header>
      <AnimatePresence>
        {menu && <SiteMenu onClose={() => { setMenu(false); toggler.current?.focus({ preventScroll: true }) }} onSignOut={signOut} />}
      </AnimatePresence>

      <main id="main">
        <AnimatePresence mode="wait" initial={false}>
          <motion.div key={location.pathname} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -6 }} transition={{ duration: 0.45, ease: EASE }}>
            {outlet}
          </motion.div>
        </AnimatePresence>
      </main>

      <footer className="site-footer">
        <div className="wrap">
          <div className="footer-grid">
            <div><div className="mono">Ichangu Narayan</div>
              <p style={{ marginTop: 10 }}>A public library of many branches. Books lent freely, returned gladly, and catalogued with care.</p></div>
            <div><div className="mono">Pages</div><ul><li><Link to="/">Catalogue</Link></li>{isAuthed && <li><Link to="/app">The app</Link></li>}</ul></div>
            <div><div className="mono">Account</div><ul>
              {isAuthed ? <>
                <li><Link to="/app/account">Password &amp; profile</Link></li>
                <li><a href="#" onClick={(e) => { e.preventDefault(); signOut() }}>Log out</a></li>
              </> : <>
                <li><Link to="/register">Become a member</Link></li>
                <li><Link to="/login">Sign in</Link></li>
              </>}</ul></div>
            <div><div className="mono">Visit</div><ul><li>Any branch desk</li><li>Open daily</li></ul></div>
          </div>
          <div className="footer-base">
            <span>© MMXXVI Ichangu Narayan Library</span>
            <span style={{ display: 'inline-flex', border: '1px solid var(--rule)' }}>
              <span style={{ padding: '2px 6px' }}>I</span><span style={{ padding: '2px 6px', borderLeft: '1px solid var(--rule)' }}>XIV</span></span>
            <span>Borrowed, not kept.</span>
            <button onClick={() => window.scrollTo({ top: 0, behavior: 'smooth' })}>Back to top ↑</button>
          </div>
        </div>
      </footer>
    </>
  )
}
