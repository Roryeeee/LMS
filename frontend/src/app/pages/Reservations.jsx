import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useQueryClient } from '@tanstack/react-query'
import { api, errMsg } from '../../auth'
import { date } from '../../format'
import { useMyReservations } from '../../hooks'
import { Button } from '../../components/ui'
import StatusBadge from '../../components/StatusBadge'
import { useToast } from '../../components/Toast'
import { ConfirmDialog, DataTable, PageHeader, Panel, Tabs } from '../components'

function Detail({ r }) {
  if (r.status === 'approved') return <>Collect by {date(r.expires_at)}<span className="cell-sub">{r.branch_name} · barcode {r.copy_barcode}</span></>
  if (r.status === 'pending') return <>In the queue<span className="cell-sub">{r.available_copies > 0 ? `${r.available_copies} on the shelf now` : 'None on the shelf yet'}</span></>
  if (r.status === 'rejected') return <>Not approved{r.note && <span className="cell-sub">{r.note}</span>}</>
  if (r.status === 'expired') return <>Not collected in time</>
  if (r.status === 'collected') return <>Borrowed</>
  return <>—</>
}

export default function Reservations() {
  const toast = useToast()
  const qc = useQueryClient()
  const [tab, setTab] = useState('active')
  const [target, setTarget] = useState(null)
  const [busy, setBusy] = useState(false)
  const list = useMyReservations(tab)
  const active = useMyReservations('active')
  const ready = (active.data?.results ?? []).filter((r) => r.status === 'approved')

  const cancel = async () => {
    setBusy(true)
    try {
      await api.post(`/me/reservations/${target.id}/cancel/`)
      toast(target.status === 'approved' ? 'Hold released.' : 'Request cancelled.')
      qc.invalidateQueries({ queryKey: ['myreservations'] }); qc.invalidateQueries({ queryKey: ['books'] })
    } catch (e) { toast(errMsg(e), true) } finally { setBusy(false); setTarget(null) }
  }

  return (
    <>
      <PageHeader title="Reservations" description="Ask the library to hold a book. A librarian reviews each request, and an approved book waits for you at a branch for 3 days."
        actions={<Button to="/app/catalogue" variant="ghost" arrow={false}>Find a book</Button>} />
      {ready.length > 0 && (
        <Panel title="Ready to collect" meta={`${ready.length}`} flush>
          <ul className="activity">{ready.map((r) => (
            <li key={r.id} style={{ gridTemplateColumns: 'minmax(0,1fr) auto' }}>
              <span className="what">{r.book_title} <span>· {r.branch_name} · barcode {r.copy_barcode}</span></span>
              <span className="mono accent">By {date(r.expires_at)}</span></li>))}</ul>
        </Panel>)}
      <Panel flush>
        <div style={{ padding: '4px 18px 0' }}>
          <Tabs value={tab} onChange={setTab} tabs={[{ id: 'active', label: 'Active' }, { id: 'history', label: 'Past' }]} />
        </div>
        <DataTable key={tab} loading={list.isLoading} error={list.isError} rows={list.data?.results}
          empty={tab === 'active'
            ? { title: 'No active reservations', text: <>Open any book and choose “Request to reserve”. <Link to="/app/catalogue">Browse the catalogue</Link>.</> }
            : { title: 'No past reservations' }}
          columns={[
            { key: 'book', header: 'Book', render: (r) => <><span className="cell-title">{r.book_title}</span><span className="cell-sub">{r.authors.join(', ')}</span></> },
            { key: 'requested', header: 'Requested', render: (r) => date(r.requested_at) },
            { key: 'status', header: 'Status', render: (r) => <StatusBadge status={r.status} /> },
            { key: 'detail', header: 'Details', render: (r) => <Detail r={r} /> },
            { key: 'actions', header: '', align: 'num', render: (r) => (r.status === 'pending' || r.status === 'approved')
              ? <Button variant="quiet" arrow={false} onClick={() => setTarget(r)}>{r.status === 'approved' ? 'Release' : 'Cancel'}</Button> : null },
          ]} />
      </Panel>
      <ConfirmDialog open={!!target} danger title={target?.status === 'approved' ? 'Release this hold?' : 'Cancel this request?'}
        confirmLabel={target?.status === 'approved' ? 'Release hold' : 'Cancel request'} busy={busy} onClose={() => setTarget(null)} onConfirm={cancel}>
        {target?.status === 'approved' ? `“${target.book_title}” goes back on the shelf for other members.` : `You will leave the queue for “${target?.book_title}”.`}
      </ConfirmDialog>
    </>
  )
}
