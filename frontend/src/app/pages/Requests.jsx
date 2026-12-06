import { useEffect, useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { api, errMsg } from '../../auth'
import { date } from '../../format'
import { Button, Field } from '../../components/ui'
import StatusBadge from '../../components/StatusBadge'
import { useToast } from '../../components/Toast'
import { ConfirmDialog, DataTable, Modal, PageHeader, Pager, Panel, SearchInput, Subhead, Tabs, Toolbar, useDebounced } from '../components'

const TABS = [{ id: 'pending', label: 'Pending' }, { id: 'approved', label: 'On hold' }, { id: 'history', label: 'History' }, { id: 'all', label: 'All' }]

function ApproveModal({ res, onClose, onDone }) {
  const toast = useToast()
  const [copy, setCopy] = useState('')
  const [busy, setBusy] = useState(false)
  const copies = useQuery({ queryKey: ['copies', String(res?.book)], enabled: !!res, queryFn: () => api.get(`/catalog/books/${res.book}/copies/`).then((r) => r.data) })
  const free = (copies.data ?? []).filter((c) => c.status === 'available')
  useEffect(() => { if (free.length && !free.some((c) => String(c.id) === String(copy))) setCopy(String(free[0].id)) }, [free.length]) // eslint-disable-line react-hooks/exhaustive-deps

  const approve = async (e) => {
    e.preventDefault()
    setBusy(true)
    try {
      await api.post(`/staff/reservations/${res.id}/approve/`, { copy: Number(copy) })
      toast(`Held for ${res.member_name}. They have been emailed.`); onDone()
    } catch (err) { toast(errMsg(err), true); onDone() } finally { setBusy(false) }
  }
  return (
    <Modal open={!!res} onClose={onClose} eyebrow="Approve request" title={res ? `Hold “${res.book_title}”.` : ''}>
      {res && <form className="form" onSubmit={approve}>
        <p style={{ margin: 0, fontSize: '.9rem' }}>For <strong>{res.member_name}</strong>. The chosen copy is marked Reserved and held for 3 days.</p>
        {copies.isLoading ? <p className="mono">Loading copies…</p> : free.length === 0
          ? <p className="form-error">No copy is on the shelf right now. Approve once one is returned.</p>
          : <Field label="Copy to hold">
            <select value={copy} onChange={(e) => setCopy(e.target.value)}>
              {free.map((c) => <option key={c.id} value={c.id}>{c.barcode} · {c.branch_name}{c.condition_notes ? ` · ${c.condition_notes}` : ''}</option>)}
            </select></Field>}
        <div className="modal-actions">
          <Button type="button" variant="ghost" arrow={false} onClick={onClose}>Cancel</Button>
          <Button disabled={busy || free.length === 0}>{busy ? 'Holding…' : 'Approve and hold'}</Button>
        </div>
      </form>}
    </Modal>
  )
}

function RejectModal({ res, onClose, onDone }) {
  const toast = useToast()
  const [note, setNote] = useState('')
  const [busy, setBusy] = useState(false)
  const reject = async (e) => {
    e.preventDefault()
    setBusy(true)
    try { await api.post(`/staff/reservations/${res.id}/reject/`, { note }); toast('Request rejected.'); setNote(''); onDone() }
    catch (err) { toast(errMsg(err), true) } finally { setBusy(false) }
  }
  return (
    <Modal open={!!res} onClose={onClose} eyebrow="Reject request" title={res ? `Decline “${res.book_title}”?` : ''}>
      <form className="form" onSubmit={reject}>
        <Field label="Note to the member" hint="Optional. It is included in the email."><textarea rows={3} value={note} onChange={(e) => setNote(e.target.value)} maxLength={300} placeholder="e.g. Reference copy, cannot be lent" /></Field>
        <div className="modal-actions">
          <Button type="button" variant="ghost" arrow={false} onClick={onClose}>Cancel</Button>
          <Button className="danger" disabled={busy}>{busy ? 'Rejecting…' : 'Reject'}</Button>
        </div>
      </form>
    </Modal>
  )
}

export default function Requests() {
  const toast = useToast()
  const qc = useQueryClient()
  const [tab, setTab] = useState('pending')
  const [q, setQ] = useState('')
  const [page, setPage] = useState(1)
  const [approving, setApproving] = useState(null)
  const [rejecting, setRejecting] = useState(null)
  const [releasing, setReleasing] = useState(null)
  const [busy, setBusy] = useState(false)
  const term = useDebounced(q.trim())
  useEffect(() => setPage(1), [tab, term])

  const list = useQuery({ queryKey: ['requests', { tab, term, page }], placeholderData: (p) => p, refetchInterval: 60_000,
    queryFn: () => api.get('/staff/reservations/', { params: { status: tab, q: term, page } }).then((r) => r.data) })
  const refresh = () => ['requests', 'dashboard', 'books', 'copies', 'inventory'].forEach((k) => qc.invalidateQueries({ queryKey: [k] }))

  const release = async () => {
    setBusy(true)
    try { await api.post(`/staff/reservations/${releasing.id}/cancel/`); toast('Released.'); refresh() }
    catch (e) { toast(errMsg(e), true) } finally { setBusy(false); setReleasing(null) }
  }

  return (
    <>
      <PageHeader title="Requests" description="Members asking for a book to be held. Approve one to reserve a copy for them, oldest requests first." />
      <Panel flush>
        <div style={{ padding: '4px 18px 0' }}><Tabs value={tab} onChange={setTab} tabs={TABS} /></div>
        <Toolbar>
          <SearchInput value={q} onChange={setQ} placeholder="Search member or title" />
          <span className="mono tb-count">{list.data ? `${list.data.count} ${list.data.count === 1 ? 'request' : 'requests'}` : ''}</span>
        </Toolbar>
        <DataTable loading={list.isLoading} error={list.isError} rows={list.data?.results}
          empty={{ title: tab === 'pending' ? 'No pending requests' : 'Nothing here', text: tab === 'pending' ? 'New requests from members appear here.' : undefined }}
          columns={[
            { key: 'member', header: 'Member', render: (r) => <><span className="cell-title">{r.member_name}</span><span className="cell-sub">{r.member_email}</span></> },
            { key: 'book', header: 'Book', render: (r) => <><span className="cell-title">{r.book_title}</span><span className="cell-sub">{r.authors.join(', ')}</span></> },
            { key: 'requested', header: 'Requested', render: (r) => date(r.requested_at) },
            { key: 'shelf', header: 'On the shelf', render: (r) => r.status === 'pending'
              ? <span className={`status ${r.available_copies > 0 ? 'ok' : 'neutral'}`}>{r.available_copies > 0 ? `${r.available_copies} free` : 'None free'}</span>
              : r.status === 'approved' ? <span className="cell-sub" style={{ display: 'inline' }}>{r.copy_barcode} · until {date(r.expires_at)}</span> : '—' },
            { key: 'status', header: 'Status', render: (r) => <StatusBadge status={r.status} /> },
            { key: 'actions', header: '', align: 'num', render: (r) => r.status === 'pending' ? (
              <span style={{ display: 'inline-flex', gap: 6 }}>
                <Button arrow={false} disabled={r.available_copies === 0} title={r.available_copies === 0 ? 'No copy free yet' : undefined} onClick={() => setApproving(r)}>Approve</Button>
                <Button variant="quiet" arrow={false} onClick={() => setRejecting(r)}>Reject</Button>
              </span>) : r.status === 'approved' ? <Button variant="ghost" arrow={false} onClick={() => setReleasing(r)}>Release</Button> : null },
          ]} />
        <Pager page={page} count={list.data?.count} onPage={setPage} />
      </Panel>
      <ApproveModal res={approving} onClose={() => setApproving(null)} onDone={() => { setApproving(null); refresh() }} />
      <RejectModal res={rejecting} onClose={() => setRejecting(null)} onDone={() => { setRejecting(null); refresh() }} />
      <ConfirmDialog open={!!releasing} danger title="Release this hold?" confirmLabel="Release hold" busy={busy} onClose={() => setReleasing(null)} onConfirm={release}>
        {releasing && `“${releasing.book_title}” (${releasing.copy_barcode}) goes back on the shelf and ${releasing.member_name}'s reservation is cancelled.`}
      </ConfirmDialog>
    </>
  )
}
