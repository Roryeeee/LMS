import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { api, useAuth } from '../../auth'
import { date, datetime, dueLabel, hoursLeft, money } from '../../format'
import { useMe, useMyLoans, useMyReservations } from '../../hooks'
import { Button } from '../../components/ui'
import StatusBadge from '../../components/StatusBadge'
import { DataTable, Kpis, PageHeader, Panel } from '../components'

function MemberOverview() {
  const { user } = useAuth()
  const { data, isLoading, isError } = useMyLoans()
  const me = useMe().data
  const ready = (useMyReservations('active').data?.results ?? []).filter((r) => r.status === 'approved')
  const open = (data?.results ?? []).filter((l) => !l.returned_at)
  const soon = open.filter((l) => { const h = hoursLeft(l.due_date); return h > 0 && h <= 48 })
  const overdue = open.filter((l) => l.status === 'overdue')
  const byDue = [...open].sort((a, b) => new Date(a.due_date) - new Date(b.due_date)).slice(0, 4)
  return (
    <>
      <PageHeader title={`Hello, ${user.first_name || user.name}.`} description="Your loans, what is due next, and anything owed."
        actions={<Button to="/app/catalogue" variant="ghost" arrow={false}>Browse the catalogue</Button>} />
      <Kpis items={[
        { label: 'On loan', value: open.length },
        { label: 'Due within 48h', value: soon.length, tone: soon.length ? 'accent' : undefined },
        { label: 'Overdue', value: overdue.length, tone: overdue.length ? 'alert' : undefined },
        { label: 'Ready to collect', value: ready.length, tone: ready.length ? 'accent' : undefined, note: ready.length ? 'Held at a branch' : undefined },
        { label: 'Balance', value: Number(me?.outstanding_fines ?? 0), format: money, note: Number(me?.outstanding_fines) > 0 ? 'Settle at any desk' : 'Nothing owed' },
      ]} />
      {ready.length > 0 && (
        <Panel title="Ready to collect" meta={`${ready.length}`} flush actions={<Link to="/app/reservations" className="mono">Reservations →</Link>}>
          <ul className="activity">{ready.map((r) => (
            <li key={r.id} style={{ gridTemplateColumns: 'minmax(0,1fr) auto' }}>
              <span className="what">{r.book_title} <span>· {r.branch_name} · barcode {r.copy_barcode}</span></span>
              <span className="mono accent">By {date(r.expires_at)}</span></li>))}</ul>
        </Panel>)}
      <div className="grid-2">
        <Panel title="Current loans" meta={`${open.length}`} flush actions={<Link to="/app/loans" className="mono">All loans →</Link>}>
          <DataTable loading={isLoading} error={isError} rows={open}
            empty={{ title: 'Nothing on loan', text: 'Browse the catalogue, then borrow at any branch desk.' }}
            columns={[
              { key: 'title', header: 'Title', render: (l) => <><span className="cell-title">{l.title}</span><span className="cell-sub">{l.barcode}</span></> },
              { key: 'due', header: 'Due', render: (l) => date(l.due_date) },
              { key: 'status', header: 'Status', render: (l) => <StatusBadge status={l.status} /> },
            ]} />
        </Panel>
        <Panel title="Due next" flush>
          {byDue.length === 0 ? <div className="dt-empty">No upcoming due dates.</div> : (
            <ul className="activity">{byDue.map((l) => (
              <li key={l.id} style={{ gridTemplateColumns: 'minmax(0,1fr) auto' }}>
                <span className="what">{l.title}</span><span className="mono accent">{dueLabel(l)}</span></li>))}</ul>)}
        </Panel>
      </div>
    </>
  )
}

function LibrarianDashboard() {
  const dash = useQuery({ queryKey: ['dashboard'], queryFn: () => api.get('/staff/dashboard/').then((r) => r.data), refetchInterval: 60_000 })
  const overdue = useQuery({ queryKey: ['overdue', 'preview'], queryFn: () => api.get('/staff/overdue/').then((r) => r.data) })
  const d = dash.data
  return (
    <>
      <PageHeader title="Dashboard" description="What is happening across every branch right now."
        actions={<><Button to="/app/members" variant="ghost" arrow={false}>Members</Button><Button to="/app/desk">Open the desk</Button></>} />
      <Kpis items={[
        { label: 'Loans today', value: d?.loans_today ?? '—' },
        { label: 'Returns today', value: d?.returns_today ?? '—' },
        { label: 'On loan', value: d?.active_loans ?? '—' },
        { label: 'Overdue', value: d?.overdue ?? '—', tone: d?.overdue ? 'alert' : undefined },
        { label: 'Requests', value: d?.reservations_pending ?? '—', tone: d?.reservations_pending ? 'accent' : undefined, note: d?.reservations_approvable ? `${d.reservations_approvable} can be approved now` : undefined },
        { label: 'On the shelf', value: d?.copies_available ?? '—', note: d ? `of ${d.copies_total} copies` : undefined },
        { label: 'Members', value: d?.members ?? '—' },
        { label: 'Fines owed', value: Number(d?.fines_outstanding ?? 0), format: money, tone: Number(d?.fines_outstanding) > 0 ? 'accent' : undefined },
      ]} />
      <div className="grid-2">
        <Panel title="Recent activity" flush>
          {dash.isLoading ? <div className="dt-empty">Loading…</div> : d?.recent?.length ? (
            <ul className="activity">{d.recent.map((e, i) => (
              <li key={i}>
                <span className="mono">{datetime(e.at)}</span>
                <span className="what">{e.title} <span>· {e.kind === 'issued' ? 'issued to' : 'returned by'} {e.member}</span></span>
                <span className={`status ${e.kind === 'issued' ? 'neutral' : 'ok'}`}>{e.kind}</span></li>))}</ul>
          ) : <div className="dt-empty"><span className="serif">Quiet so far</span>Loans and returns appear here as they happen.</div>}
        </Panel>
        <div>
          <Panel title="Overdue" meta={overdue.data ? `${overdue.data.count}` : undefined} flush actions={<Link to="/app/overdue" className="mono">View all →</Link>}>
            <DataTable loading={overdue.isLoading} rows={(overdue.data?.results ?? []).slice(0, 5)} skeletonRows={3}
              empty={{ title: 'All caught up', text: 'No loans are overdue.' }}
              columns={[
                { key: 'title', header: 'Title', render: (l) => <><span className="cell-title">{l.title}</span><span className="cell-sub">{l.member_email}</span></> },
                { key: 'fine', header: 'Fine', align: 'num', render: (l) => money(l.fine_amount) },
              ]} />
          </Panel>
          <Panel title="Shortcuts">
            <div style={{ display: 'grid', gap: 10 }}>
              <Button to="/app/books" variant="ghost">Add a book</Button>
              <Button to="/app/inventory" variant="ghost">Check inventory</Button>
              <Button to="/app/staff" variant="ghost">New librarian</Button>
            </div>
          </Panel>
        </div>
      </div>
    </>
  )
}

export default function Home() {
  const { isLibrarian } = useAuth()
  return isLibrarian ? <LibrarianDashboard /> : <MemberOverview />
}
