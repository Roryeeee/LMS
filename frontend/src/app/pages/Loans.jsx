import { useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { api, errMsg } from '../../auth'
import { date, dueLabel, money } from '../../format'
import { useMyLoans } from '../../hooks'
import { Button } from '../../components/ui'
import StatusBadge from '../../components/StatusBadge'
import { useToast } from '../../components/Toast'
import { DataTable, PageHeader, Panel, Tabs } from '../components'

export default function Loans() {
  const toast = useToast()
  const qc = useQueryClient()
  const [tab, setTab] = useState('active')
  const [renewing, setRenewing] = useState(null)
  const { data, isLoading, isError } = useMyLoans()
  const all = data?.results ?? []
  const rows = all.filter((l) => (tab === 'active' ? !l.returned_at : !!l.returned_at))
  const renew = async (loan) => {
    setRenewing(loan.id)
    try {
      const { data: out } = await api.post(`/me/loans/${loan.id}/renew/`)
      toast(`Renewed. Now due ${date(out.due_date)}.`)
      qc.invalidateQueries({ queryKey: ['myloans'] })
    } catch (e) { toast(errMsg(e), true) } finally { setRenewing(null) }
  }
  return (
    <>
      <PageHeader title="My loans" description="Everything you have borrowed. A reminder is emailed 48 hours before each due date." />
      <Panel flush>
        <div style={{ padding: '4px 18px 0' }}>
          <Tabs value={tab} onChange={setTab} tabs={[
            { id: 'active', label: `Active (${all.filter((l) => !l.returned_at).length})` },
            { id: 'history', label: `History (${all.filter((l) => l.returned_at).length})` }]} />
        </div>
        <DataTable loading={isLoading} error={isError} rows={rows} key={tab}
          empty={tab === 'active' ? { title: 'Nothing on loan', text: 'Browse the catalogue, then borrow at any branch desk.' } : { title: 'No history yet' }}
          columns={[
            { key: 'title', header: 'Title', sort: (l) => l.title.toLowerCase(), render: (l) => <><span className="cell-title">{l.title}</span><span className="cell-sub">{l.barcode}</span></> },
            { key: 'borrowed', header: 'Borrowed', sort: (l) => l.borrowed_at, render: (l) => date(l.borrowed_at) },
            { key: 'due', header: tab === 'active' ? 'Due' : 'Returned', sort: (l) => l.due_date, render: (l) => tab === 'active' ? <>{date(l.due_date)}<span className="cell-sub">{dueLabel(l)}</span></> : date(l.returned_at) },
            { key: 'status', header: 'Status', render: (l) => <StatusBadge status={l.status} /> },
            ...(tab === 'active' ? [{ key: 'renew', header: '', render: (l) => l.renewals_left > 0 && l.status !== 'overdue'
              ? <Button variant="quiet" arrow={false} disabled={renewing === l.id} onClick={() => renew(l)}>Renew</Button> : null }] : []),
            { key: 'fine', header: 'Fine', align: 'num', sort: (l) => Number(l.fine_amount), render: (l) => Number(l.fine_amount) ? money(l.fine_amount) : '—' },
          ]} />
      </Panel>
    </>
  )
}
