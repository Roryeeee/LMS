import { motion } from 'motion/react'
import { EASE } from '../motion'
import Token from './Token'

/** Result card shown after an action, e.g. a loan being issued. */
export default function TokenCard({ eyebrow, number, label = 'NO.', message, foot = [], badge = ['I', 'MMXXVI'], error = false }) {
  return (
    <motion.div className={`token-card${error ? ' error' : ''}`} role="status"
      initial={{ opacity: 0, y: 18, scale: 0.98 }} animate={{ opacity: 1, y: 0, scale: 1 }} exit={{ opacity: 0, y: 10 }}
      transition={{ duration: 0.6, ease: EASE }}>
      <div className="top"><span className="mono">{eyebrow}</span>
        <span className="badge-box">{badge.map((b) => <span key={b}>{b}</span>)}</span></div>
      {!error && (
        <div className="body">
          <motion.div initial={{ rotate: -120, scale: 0.6 }} animate={{ rotate: 0, scale: 1 }} transition={{ type: 'spring', stiffness: 90, damping: 14 }}>
            <Token number={number} label={label} size={92} />
          </motion.div>
          <div><div className="mono">{label}</div><div className="num">{number}</div></div>
        </div>
      )}
      <p className="msg" style={error ? { marginTop: 14 } : undefined}>{message}</p>
      {foot.length > 0 && <div className="foot">{foot.map((f) => <span className="mono" key={f}>{f}</span>)}</div>}
    </motion.div>
  )
}
