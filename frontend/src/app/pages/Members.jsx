import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { api, errMsg } from '../../auth'
import { date, money } from '../../format'
import { Button, Field } from '../../components/ui'
import StatusBadge from '../../components/StatusBadge'
import { useToast } from '../../components/Toast'
import { ConfirmDialog, DataTable, Drawer, KV, PageHeader, Pager, Panel, SearchInput, Select, Subhead, Toolbar, useDebounced } from '../components'

function MemberDrawer({ id, onClose }) {
  const toast = useToast()
  const qc = useQueryClient()
  const [limit, setLimit] = useState('')
  const [phone, setPhone] = useState('')
  const [amount, setAmount] = useState('')
  const [waive, setWaive] = useState({ amount: '', reason: '' })
  const [confirm, setConfirm] = useState(false)
  const [busy, setBusy] = useState(false)
  const member = useQuery({ queryKey: ['member', id], enabled: !!id, queryFn: () => api.get(`/staff/members/${id}/`).then((r) => r.data) })
  const loans = useQuery({ queryKey: ['member-loans', id], enabled: !!id, queryFn: () => api.get(`/staff/members/${id}/loans/`).then((r) => r.data) })
  const history = useQuery({ queryKey: ['member-payments', id], enabled: !!id, queryFn: () => api.get(`/staff/members/${id}/payments/history/`).then((r) => r.data) })
  const m = member.data
  useEffect(() => { if (m) { setLimit(String(m.max_active_loans)); setPhone(m.phone ?? ''); setAmount('') } }, [m?.id, m?.max_active_loans, m?.phone]) // eslint-disable-line react-hooks/exhaustive-deps

  const refresh = () => ['member', 'member-loans', 'member-payments', 'members', 'dashboard'].forEach((k) => qc.invalidateQueries({ queryKey: [k] }))
  const patch = async (body, ok) => {
    setBusy(true)
    try { await api.patch(`/staff/members/${id}/`, body); toast(ok); refresh() } catch (e) { toast(errMsg(e), true) } finally { setBusy(false); setConfirm(false) }
  }
  const pay = async (e) => {
    e.preventDefault()
    setBusy(true)
    try { await api.post(`/staff/members/${id}/payments/`, { amount }); toast(`Payment of ${money(amount)} recorded.`); setAmount(''); refresh() }
    catch (err) { toast(errMsg(err), true) } finally { setBusy(false) }
  }

  const waiveFine = async (e) => {
    e.preventDefault()
    setBusy(true)
    try {
      await api.post(`/staff/members/${id}/waivers/`, waive)
      toast(`${money(waive.amount)} waived.`); setWaive({ amount: '', reason: '' }); refresh()
    } catch (err) { toast(errMsg(err), true) } finally { setBusy(false) }
  }

  return (
    <Drawer open={!!id} onClose={onClose} eyebrow={m ? (m.is_suspended ? 'Suspended member' : 'Member') : 'Member'} title={m?.name ?? 'Loading…'}>
      {m && <>
        <KV rows={[['Email', m.email], ['Joined', date(m.created_at)], ['On loan', `${m.active_loans} of ${m.max_active_loans}`],
          ['Balance', <span style={{ color: Number(m.outstanding_fines) > 0 ? 'var(--accent)' : undefined }}>{money(m.outstanding_fines)}</span>],
          ['Status', <span className={`status ${m.is_suspended ? 'bad' : 'ok'}`}>{m.is_suspended ? 'Suspended' : 'Active'}</span>]]} />

        <Subhead>Account</Subhead>
        <form className="form" onSubmit={(e) => { e.preventDefault(); patch({ max_active_loans: Number(limit), phone }, 'Account updated.') }}>
          <div className="form-row">
            <Field label="Loan limit"><input type="number" min="0" max="50" value={limit} onChange={(e) => setLimit(e.target.value)} required /></Field>
            <Field label="Phone"><input value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="Optional" /></Field>
          </div>
          <div className="form-foot">
            <Button disabled={busy}>Save</Button>
            <Button type="button" variant="ghost" arrow={false} disabled={busy} onClick={() => (m.is_suspended ? patch({ is_suspended: false }, 'Member reinstated.') : setConfirm(true))}>
              {m.is_suspended ? 'Reinstate' : 'Suspend'}
            </Button>
          </div>
        </form>

        <Subhead>Record a payment</Subhead>
        {Number(m.outstanding_fines) > 0 ? (
          <form className="form" onSubmit={pay}>
            <Field label={`Amount received (owes ${money(m.outstanding_fines)})`}>
              <input type="number" step="0.01" min="0.01" max={m.outstanding_fines} value={amount} onChange={(e) => setAmount(e.target.value)} placeholder="0.00" required />
            </Field>
            <div className="form-foot">
              <Button disabled={busy}>Record payment</Button>
              <Button type="button" variant="quiet" arrow={false} onClick={() => setAmount(m.outstanding_fines)}>Pay in full</Button>
            </div>
          </form>
        ) : <p className="mono">Nothing owed.</p>}

        {Number(m.outstanding_fines) > 0 && <>
          <Subhead>Waive a fine</Subhead>
          <form className="form" onSubmit={waiveFine}>
            <div className="form-row">
              <Field label="Amount"><input type="number" step="0.01" min="0.01" max={m.outstanding_fines} value={waive.amount} onChange={(e) => setWaive({ ...waive, amount: e.target.value })} placeholder="0.00" required /></Field>
              <Field label="Reason"><input value={waive.reason} maxLength={200} onChange={(e) => setWaive({ ...waive, reason: e.target.value })} placeholder="Why is it being waived?" required /></Field>
            </div>
            <div className="form-foot"><Button variant="ghost" disabled={busy}>Waive the fine</Button></div>
          </form>
        </>}

        <Subhead>Payments</Subhead>
        <Panel flush>
          <DataTable loading={history.isLoading} rows={history.data?.results} skeletonRows={2} empty={{ title: 'No payments yet' }}
            columns={[
              { key: 'when', header: 'Date', render: (p) => date(p.created_at) },
              { key: 'kind', header: 'Type', render: (p) => <>{p.kind === 'waiver' ? 'Waived' : 'Paid'}{p.reason && <span className="cell-sub">{p.reason}</span>}</> },
              { key: 'amount', header: 'Amount', align: 'num', render: (p) => money(p.amount) },
            ]} />
        </Panel>

        <Subhead>Loans</Subhead>
        <Panel flush>
          <DataTable loading={loans.isLoading} rows={loans.data?.results} skeletonRows={3} empty={{ title: 'No loans yet' }}
            columns={[
              { key: 'title', header: 'Title', render: (l) => <><span className="cell-title">{l.title}</span><span className="cell-sub">{l.barcode}</span></> },
              { key: 'due', header: 'Due', render: (l) => date(l.due_date) },
              { key: 'status', header: 'Status', align: 'num', render: (l) => <StatusBadge status={l.status} /> },
            ]} />
        </Panel>
      </>}
      <ConfirmDialog open={confirm} danger title={`Suspend ${m?.name ?? 'this member'}?`} confirmLabel="Suspend" busy={busy}
        onClose={() => setConfirm(false)} onConfirm={() => patch({ is_suspended: true }, 'Member suspended.')}>
        They will not be able to borrow until reinstated. Books already on loan stay on loan.
      </ConfirmDialog>
    </Drawer>
  )
}

export default function Members() {
  const [sp, setSp] = useSearchParams()
  const [q, setQ] = useState('')
  const [suspended, setSuspended] = useState('')
  const [page, setPage] = useState(1)
  const term = useDebounced(q.trim())
  const memberId = sp.get('member')
  useEffect(() => setPage(1), [term, suspended])

  const members = useQuery({ queryKey: ['members', { term, suspended, page }], placeholderData: (p) => p,
    queryFn: () => api.get('/staff/members/', { params: { q: term, suspended, page } }).then((r) => r.data) })
  const open = (id) => setSp((p) => { const n = new URLSearchParams(p); n.set('member', id); return n })
  const close = () => setSp((p) => { const n = new URLSearchParams(p); n.delete('member'); return n })

  return (
    <>
      <PageHeader title="Members" description="Everyone with a library account. Select a member to see their loans, edit their limit, suspend them or record a payment." />
      <Panel flush>
        <Toolbar>
          <SearchInput value={q} onChange={setQ} placeholder="Search name or email" />
          <Select label="Status" value={suspended} onChange={setSuspended} options={[{ value: '', label: 'Any status' }, { value: 'false', label: 'Active' }, { value: 'true', label: 'Suspended' }]} />
          <span className="mono tb-count">{members.data ? `${members.data.count} members` : ''}</span>
        </Toolbar>
        <DataTable loading={members.isLoading} error={members.isError} rows={members.data?.results} onRowClick={(m) => open(m.id)}
          empty={{ title: 'No members found', text: 'People appear here when they sign up.' }}
          columns={[
            { key: 'name', header: 'Member', sort: (m) => m.name.toLowerCase(), render: (m) => <><span className="cell-title">{m.name}</span><span className="cell-sub">{m.email}</span></> },
            { key: 'loans', header: 'On loan', sort: (m) => m.active_loans, render: (m) => `${m.active_loans} / ${m.max_active_loans}` },
            { key: 'fines', header: 'Balance', align: 'num', sort: (m) => Number(m.outstanding_fines), render: (m) => Number(m.outstanding_fines) ? <span style={{ color: 'var(--accent)' }}>{money(m.outstanding_fines)}</span> : '—' },
            { key: 'status', header: 'Status', align: 'num', render: (m) => <span className={`status ${m.is_suspended ? 'bad' : 'ok'}`}>{m.is_suspended ? 'Suspended' : 'Active'}</span> },
          ]} />
        <Pager page={page} count={members.data?.count} onPage={setPage} />
      </Panel>
      <MemberDrawer id={memberId} onClose={close} />
    </>
  )
}
