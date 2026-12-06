import { useId, useState } from 'react'
import { Link } from 'react-router-dom'
import { AnimatePresence, motion } from 'motion/react'
import { CountUp, EASE, Reveal, Stagger, staggerChild } from '../motion'

const MotionLink = (motion.create || motion)(Link)

export const Eyebrow = ({ children }) => <span className="eyebrow">{children}</span>

export function SectionHead({ eyebrow, title, aside }) {
  return (
    <Reveal className="section-head">
      <div>{eyebrow && <Eyebrow>{eyebrow}</Eyebrow>}<h2>{title}</h2></div>
      {aside && <p className="aside">{aside}</p>}
    </Reveal>
  )
}

export function Button({ children, to, variant, arrow = true, className = '', ...props }) {
  const cls = `btn ${variant ?? ''} ${arrow ? '' : 'no-arrow'} ${className}`.trim()
  const inner = <>{children}{arrow && <span className="arrow" aria-hidden="true">→</span>}</>
  return to ? <Link to={to} className={cls} {...props}>{inner}</Link> : <button className={cls} {...props}>{inner}</button>
}

/** items: [{ label, value, format? }] — numeric values count up. */
export function Stats({ items }) {
  return (
    <Stagger className="stats" style={{ '--cols': items.length }}>
      {items.map((s) => (
        <motion.div key={s.label} variants={staggerChild}>
          <div className="mono">{s.label}</div>
          <div className="value"><CountUp value={s.value} format={s.format} /></div>
        </motion.div>
      ))}
    </Stagger>
  )
}

export function Ledger({ children, className = '' }) {
  return <Stagger className={`ledger ${className}`}>{children}</Stagger>
}

export function LedgerRow({ num, title, sub, body, meta, to, actions }) {
  const content = <>
    <span className="ledger-num">{num}</span>
    <span className="ledger-title">{title}{sub && <span className="ledger-sub">{sub}</span>}</span>
    <span className="ledger-body">{body}</span>
    {actions ? <span className="actions">{actions}</span> : <span className="ledger-meta">{meta}</span>}
  </>
  return to
    ? <MotionLink to={to} className="ledger-row" variants={staggerChild}>{content}</MotionLink>
    : <motion.div className="ledger-row" variants={staggerChild}>{content}</motion.div>
}

export function SpecList({ items }) {
  return <ul className="spec">{items.map(([k, v]) => <li key={k}><span>{k}</span><span>{v}</span></li>)}</ul>
}

export function Field({ label, hint, children }) {
  return <label className="field"><span className="label">{label}</span>{children}{hint && <span className="hint">{hint}</span>}</label>
}

/** Single-choice pill group. options: [{ value, label }] */
export function Chips({ label, options, value, onChange, allowEmpty = false }) {
  return (
    <div className="field" role="group" aria-label={label}>
      {label && <span className="label">{label}</span>}
      <div className="chips">
        {options.map((o) => (
          <button type="button" key={o.value} className="chip" aria-pressed={String(o.value) === String(value)}
            onClick={() => onChange(allowEmpty && String(o.value) === String(value) ? '' : o.value)}>
            {o.label}
          </button>
        ))}
      </div>
    </div>
  )
}

export function Check({ label, checked, onChange }) {
  return <label className="check"><input type="checkbox" checked={checked} onChange={(e) => onChange(e.target.checked)} />{label}</label>
}

export function Accordion({ items }) {
  const [open, setOpen] = useState(0)
  const base = useId()
  return (
    <div className="accordion">
      {items.map((it, i) => {
        const isOpen = open === i
        return (
          <div className="acc-item" key={it.q}>
            <button className="acc-q" aria-expanded={isOpen} aria-controls={`${base}-${i}`} onClick={() => setOpen(isOpen ? -1 : i)}>
              {it.q}<span className="icon" aria-hidden="true">+</span>
            </button>
            <AnimatePresence initial={false}>
              {isOpen && (
                <motion.div id={`${base}-${i}`} className="acc-a" initial={{ height: 0, opacity: 0 }}
                  animate={{ height: 'auto', opacity: 1 }} exit={{ height: 0, opacity: 0 }} transition={{ duration: 0.45, ease: EASE }}>
                  <p>{it.a}</p>
                </motion.div>
              )}
            </AnimatePresence>
          </div>
        )
      })}
    </div>
  )
}

export function Meander({ light = false }) {
  return <div className={`meander-wrap${light ? ' light' : ''}`} aria-hidden="true"><div className="meander" /></div>
}

/** n / N FIELDS live counter. */
export function FieldCount({ filled, total }) {
  return <span className="mono" aria-live="polite">{filled} / {total} fields</span>
}
