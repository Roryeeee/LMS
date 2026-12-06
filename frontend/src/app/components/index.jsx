import { useEffect, useState } from 'react'
import { AnimatePresence, motion } from 'motion/react'
import { CountUp, EASE, Stagger, staggerChild } from '../../motion'
import { Button } from '../../components/ui'
import { useDialog } from '../../useDialog'

export function useDebounced(value, ms = 300) {
  const [v, setV] = useState(value)
  useEffect(() => { const id = setTimeout(() => setV(value), ms); return () => clearTimeout(id) }, [value, ms])
  return v
}

export function PageHeader({ title, description, actions }) {
  return (
    <div className="page-head">
      <div><h1>{title}</h1>{description && <p>{description}</p>}</div>
      {actions && <div className="actions">{actions}</div>}
    </div>
  )
}

/** items: [{ label, value, format?, note?, tone?: 'alert' | 'accent' }] */
export function Kpis({ items }) {
  return (
    <Stagger className="kpis">
      {items.map((k) => (
        <motion.div key={k.label} variants={staggerChild} className={`kpi ${k.tone ?? ''}`}>
          <div className="mono">{k.label}</div>
          <div className="value"><CountUp value={k.value} format={k.format} /></div>
          {k.note && <div className="note">{k.note}</div>}
        </motion.div>
      ))}
    </Stagger>
  )
}

export function Panel({ title, meta, actions, rust = false, flush = false, children }) {
  return (
    <section className={`pn${rust ? ' rust' : ''}`}>
      {(title || actions) && (
        <div className="pn-head"><span className="mono" style={{ color: 'var(--ink)' }}>{title}{meta && <> · <span style={{ color: 'var(--muted)' }}>{meta}</span></>}</span>{actions}</div>)}
      {flush ? children : <div className="pn-body">{children}</div>}
    </section>
  )
}

export const Toolbar = ({ children }) => <div className="toolbar">{children}</div>

export function SearchInput({ value, onChange, placeholder = 'Search' }) {
  return <div className="tb-search grow"><input type="search" aria-label={placeholder} value={value} onChange={(e) => onChange(e.target.value)} placeholder={placeholder} /></div>
}

export function Select({ label, value, onChange, options }) {
  return (
    <select className="tb-select" aria-label={label} value={value} onChange={(e) => onChange(e.target.value)}>
      {options.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
    </select>
  )
}

/**
 * columns: [{ key, header, render?(row), align?: 'num', sort?(row) -> comparable, width? }]
 * Sorting applies to the rows currently on the page.
 */
export function DataTable({ columns, rows = [], getKey = (r) => r.id, onRowClick, loading, error, empty = { title: 'Nothing here yet' }, skeletonRows = 6 }) {
  const [sort, setSort] = useState(null)
  const col = columns.find((c) => c.key === sort?.key)
  const data = col?.sort ? [...rows].sort((a, b) => {
    const x = col.sort(a), y = col.sort(b)
    return (x > y ? 1 : x < y ? -1 : 0) * (sort.dir === 'asc' ? 1 : -1)
  }) : rows
  const toggle = (c) => setSort((s) => (s?.key === c.key ? (s.dir === 'asc' ? { key: c.key, dir: 'desc' } : null) : { key: c.key, dir: 'asc' }))

  return (
    <div className="table-wrap">
      <table className="dt" role="table">
        <thead><tr role="row">{columns.map((c) => (
          <th key={c.key} role="columnheader" className={c.align} style={c.width ? { width: c.width } : undefined}
            aria-sort={sort?.key === c.key ? (sort.dir === 'asc' ? 'ascending' : 'descending') : undefined}>
            {c.sort ? <button onClick={() => toggle(c)}>{c.header}{sort?.key === c.key ? (sort.dir === 'asc' ? ' ↑' : ' ↓') : ''}</button> : c.header}
          </th>))}</tr></thead>
        <tbody>
          {loading && Array.from({ length: skeletonRows }, (_, i) => <tr key={i} className="dt-skel" role="row">{columns.map((c) => <td key={c.key} role="cell" />)}</tr>)}
          {!loading && !error && data.map((r) => (
            <tr key={getKey(r)} role="row" className={onRowClick ? 'click' : undefined} tabIndex={onRowClick ? 0 : undefined}
              onClick={onRowClick ? () => onRowClick(r) : undefined}
              onKeyDown={onRowClick ? (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); onRowClick(r) } } : undefined}>
              {columns.map((c) => <td key={c.key} role="cell" data-label={c.header || undefined} className={c.align}>{c.render ? c.render(r) : r[c.key]}</td>)}
            </tr>))}
        </tbody>
      </table>
      {error && <div className="dt-empty" role="alert"><span className="serif">Could not load this.</span>Please try again in a moment.</div>}
      {!loading && !error && rows.length === 0 && <div className="dt-empty"><span className="serif">{empty.title}</span>{empty.text}</div>}
    </div>
  )
}

export function Pager({ page, count, pageSize = 20, onPage }) {
  const pages = Math.max(1, Math.ceil((count ?? 0) / pageSize))
  if (pages <= 1) return null
  return (
    <div className="pager-bar">
      <span className="mono">Page {page} of {pages} · {count} total</span>
      <span style={{ display: 'flex', gap: 8 }}>
        <Button variant="ghost" arrow={false} disabled={page <= 1} onClick={() => onPage(page - 1)}>← Prev</Button>
        <Button variant="ghost" arrow={false} disabled={page >= pages} onClick={() => onPage(page + 1)}>Next →</Button>
      </span>
    </div>
  )
}

function DrawerInner({ onClose, eyebrow, title, children }) {
  const ref = useDialog(onClose)
  return (
    <>
      <motion.div className="overlay" onClick={onClose} initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.25 }} />
      <motion.aside ref={ref} className="drawer" role="dialog" aria-modal="true" aria-label={typeof title === 'string' ? title : 'Details'} tabIndex={-1}
        initial={{ x: '100%' }} animate={{ x: 0 }} exit={{ x: '100%' }} transition={{ duration: 0.45, ease: EASE }}>
        <div className="drawer-head">
          <div>{eyebrow && <span className="eyebrow">{eyebrow}</span>}<h2>{title}</h2></div>
          <Button variant="quiet" arrow={false} onClick={onClose} aria-label="Close">Close ✕</Button>
        </div>
        <div className="drawer-body">{children}</div>
      </motion.aside>
    </>
  )
}
export const Drawer = ({ open, ...rest }) => <AnimatePresence>{open && <DrawerInner key="drawer" {...rest} />}</AnimatePresence>

function ModalInner({ onClose, eyebrow, title, children }) {
  const ref = useDialog(onClose)
  return (
    <>
      <motion.div className="overlay" onClick={onClose} initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.2 }} />
      <motion.div ref={ref} className="modal" role="dialog" aria-modal="true" aria-label={typeof title === 'string' ? title : 'Dialog'} tabIndex={-1}
        initial={{ opacity: 0, y: -46, x: '-50%' }} animate={{ opacity: 1, y: '-50%', x: '-50%' }} exit={{ opacity: 0, y: -46, x: '-50%' }}
        transition={{ duration: 0.4, ease: EASE }}>
        {eyebrow && <span className="eyebrow">{eyebrow}</span>}
        <h2>{title}</h2>
        {children}
      </motion.div>
    </>
  )
}
export const Modal = ({ open, ...rest }) => <AnimatePresence>{open && <ModalInner key="modal" {...rest} />}</AnimatePresence>

export function ConfirmDialog({ open, title, children, confirmLabel = 'Confirm', danger = false, busy = false, onConfirm, onClose }) {
  return (
    <Modal open={open} onClose={onClose} eyebrow="Please confirm" title={title}>
      <p>{children}</p>
      <div className="modal-actions">
        <Button variant="ghost" arrow={false} onClick={onClose}>Cancel</Button>
        <Button arrow={false} className={danger ? 'danger' : ''} disabled={busy} onClick={onConfirm}>{busy ? 'Working…' : confirmLabel}</Button>
      </div>
    </Modal>
  )
}

/** tabs: [{ id, label }] */
export function Tabs({ tabs, value, onChange }) {
  return (
    <div className="tabs" role="tablist">
      {tabs.map((t) => <button key={t.id} role="tab" aria-selected={value === t.id} onClick={() => onChange(t.id)}>{t.label}</button>)}
    </div>
  )
}

export const Subhead = ({ children }) => <div className="subhead">{children}</div>

/** rows: [[label, value], ...] */
export function KV({ rows }) {
  return <dl className="kv">{rows.map(([k, v]) => <div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}</dl>
}
