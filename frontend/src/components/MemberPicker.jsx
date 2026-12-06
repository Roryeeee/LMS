import { useEffect, useState } from 'react'
import { api } from '../auth'

export default function MemberPicker({ value, onChange }) {
  const [q, setQ] = useState('')
  const [options, setOptions] = useState([])
  const [open, setOpen] = useState(false)

  useEffect(() => {
    if (q.trim().length < 2 || value) { setOptions([]); return }
    const id = setTimeout(() => api.get('/staff/members/', { params: { q } })
      .then((r) => { setOptions(r.data.results ?? r.data); setOpen(true) }).catch(() => setOptions([])), 250)
    return () => clearTimeout(id)
  }, [q, value])

  if (value) return (
    <div className="field"><span className="label">Member</span>
      <div style={{ display: 'flex', alignItems: 'baseline', gap: 14, paddingBottom: 10, borderBottom: '1px solid var(--rule)' }}>
        <span className="serif" style={{ fontSize: '1.05rem' }}>{value.name}</span>
        <span className="mono">{value.email}</span>
        <button type="button" className="btn quiet no-arrow" style={{ marginLeft: 'auto', height: 'auto' }} onClick={() => { onChange(null); setQ('') }}>Change</button>
      </div>
    </div>)
  return (
    <div className="field">
      <label className="label" htmlFor="member-search">Member</label>
      <input id="member-search" value={q} onChange={(e) => setQ(e.target.value)} onFocus={() => setOpen(true)}
        placeholder="Name or email" autoComplete="off" role="combobox" aria-expanded={open && options.length > 0} />
      {open && options.length > 0 && (
        <ul className="picker-list" role="listbox">{options.map((m) => (
          <li key={m.id}><button type="button" onClick={() => { onChange(m); setOpen(false) }}>
            <span className="serif">{m.name}</span><span className="mono">{m.email}</span></button></li>))}</ul>)}
      {open && q.trim().length >= 2 && options.length === 0 && <span className="hint">No member matches “{q}”.</span>}
    </div>)
}
