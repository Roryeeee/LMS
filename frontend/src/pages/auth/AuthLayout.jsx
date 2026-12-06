import { Link } from 'react-router-dom'
import { motion } from 'motion/react'
import { EASE } from '../../motion'
import { Eyebrow } from '../../components/ui'
import Token from '../../components/Token'

/** Split screen shared by every sign-in style page: dark story panel + the form. */
export default function AuthLayout({ eyebrow, title, lede, aside, children, footer }) {
  return (
    <div className="auth">
      <aside className="auth-aside band--dark">
        <Link to="/" className="wordmark">Ichangu Narayan Library</Link>
        <div className="token-slot" aria-hidden="true">
          <motion.div initial={{ opacity: 0, rotate: -40, scale: 0.85 }} animate={{ opacity: 1, rotate: 0, scale: 1 }} transition={{ duration: 1.1, ease: EASE }}>
            <Token number={aside?.number ?? 'I'} label={aside?.label ?? 'WELCOME'} size={230} />
          </motion.div>
        </div>
        <div>
          <Eyebrow>{aside?.eyebrow ?? 'The library'}</Eyebrow>
          <h2>{aside?.title ?? 'Borrowed, not kept.'}</h2>
          <p>{aside?.text ?? 'Every loan is numbered, every return is logged, and every book finds its way home.'}</p>
          <div className="meta" style={{ marginTop: 28 }}>© MMXXVI Ichangu Narayan Library</div>
        </div>
      </aside>
      <main className="auth-main">
        <div className="auth-top">
          <Link to="/" className="mono">← Back to the library</Link>
        </div>
        <motion.div className="auth-card" initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.6, ease: EASE, delay: 0.1 }}>
          <Eyebrow>{eyebrow}</Eyebrow>
          <h1>{title}</h1>
          {lede && <p className="lede">{lede}</p>}
          {children}
          {footer && <div className="auth-links">{footer}</div>}
        </motion.div>
      </main>
    </div>
  )
}
