import { useState } from 'react'
import { AnimatePresence } from 'motion/react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { api, errMsg } from '../../auth'
import { date, datetime, money, pad } from '../../format'
import { useRules } from '../../hooks'
import { Button, Check, Field, FieldCount } from '../../components/ui'
import MemberPicker from '../../components/MemberPicker'
import TokenCard from '../../components/TokenCard'
import { KV, PageHeader, Panel } from '../components'

const REASONS = { 409: 'That copy is no longer on the shelf.', 403: 'This member cannot borrow right now.', 400: 'That barcode was not recognised.' }
const why = (e) => e.response?.data?.detail ?? REASONS[e.response?.status] ?? errMsg(e)

export default function Desk() {
  const qc = useQueryClient()
  const rules = useRules()
  const dash = useQuery({ queryKey: ['dashboard'], queryFn: () => api.get('/staff/dashboard/').then((r) => r.data) })
  const [member, setMember] = useState(null)
  const [barcode, setBarcode] = useState('')
  const [issued, setIssued] = useState(null)
  const [ret, setRet] = useState({ barcode: '', damaged: false })
  const [returned, setReturned] = useState(null)
  const [busy, setBusy] = useState('')
  const held = useQuery({ queryKey: ['requests', 'held'], refetchInterval: 60_000, queryFn: () => api.get('/staff/reservations/', { params: { status: 'approved' } }).then((r) => r.data) })
  const refresh = () => ['requests', 'dashboard', 'overdue', 'books', 'stats', 'copies'].forEach((k) => qc.invalidateQueries({ queryKey: [k] }))

  const checkout = async (e) => {
    e.preventDefault()
    if (!member) return setIssued({ error: 'Choose a member first.' })
    setBusy('out')
    try {
      const loan = (await api.post('/staff/checkout/', { barcode: barcode.trim(), member_id: member.id })).data
      setIssued({ loan, member }); setBarcode(''); refresh()
    } catch (err) { setIssued({ error: why(err) }) } finally { setBusy('') }
  }
  const giveBack = async (e) => {
    e.preventDefault()
    setBusy('in')
    try {
      const loan = (await api.post('/staff/return/', { ...ret, barcode: ret.barcode.trim() })).data
      setReturned({ loan, damaged: ret.damaged }); setRet({ barcode: '', damaged: false }); refresh()
    } catch (err) { setReturned({ error: why(err) }) } finally { setBusy('') }
  }

  return (
    <>
      <PageHeader title="Desk" description="Issue and return books. A copy is locked while its loan is written, so two desks can never lend the same book." />
      <div className="grid-even">
        <Panel title="Check out" rust>
          <form className="form" onSubmit={checkout}>
            <MemberPicker value={member} onChange={setMember} />
            <Field label="Copy barcode"><input value={barcode} onChange={(e) => setBarcode(e.target.value)} placeholder="Scan or type" required /></Field>
            <div className="form-foot">
              <Button disabled={busy === 'out'}>{busy === 'out' ? 'Issuing…' : 'Issue the loan'}</Button>
              <FieldCount filled={(member ? 1 : 0) + (barcode ? 1 : 0)} total={2} />
            </div>
          </form>
          <div className="result-card">
            <AnimatePresence mode="wait">
              {issued?.error && <TokenCard key="err" error eyebrow="Not issued" message={issued.error} />}
              {issued?.loan && <TokenCard key={issued.loan.id} eyebrow="Loan token" number={pad(issued.loan.id)} label="LOAN NO."
                message={`“${issued.loan.title}” is lent to ${issued.member.name}.${issued.loan.from_reservation ? ' Reservation collected.' : ''}`} foot={[issued.member.email, `Due ${date(issued.loan.due_date)}`, issued.loan.barcode]} />}
            </AnimatePresence>
          </div>
        </Panel>

        <Panel title="Return">
          <form className="form" onSubmit={giveBack}>
            <Field label="Copy barcode"><input value={ret.barcode} onChange={(e) => setRet({ ...ret, barcode: e.target.value })} placeholder="Scan or type" required /></Field>
            <Check label="The copy needs maintenance before it goes back out." checked={ret.damaged} onChange={(v) => setRet({ ...ret, damaged: v })} />
            <div className="form-foot">
              <Button disabled={busy === 'in'}>{busy === 'in' ? 'Logging…' : 'Log the return'}</Button>
              <FieldCount filled={ret.barcode ? 1 : 0} total={1} />
            </div>
          </form>
          <div className="result-card">
            <AnimatePresence mode="wait">
              {returned?.error && <TokenCard key="err" error eyebrow="Not logged" message={returned.error} />}
              {returned?.loan && <TokenCard key={returned.loan.id} eyebrow="Return receipt" number={pad(returned.loan.id)} label="LOAN NO."
                message={`“${returned.loan.title}” is back${returned.damaged ? ' and sent to maintenance' : ''}. ${Number(returned.loan.fine_amount) > 0 ? `A late fee of ${money(returned.loan.fine_amount)} was added.` : 'No late fee.'}`}
                foot={[returned.loan.member_email, `Returned ${date(returned.loan.returned_at)}`, returned.loan.barcode]} />}
            </AnimatePresence>
          </div>
        </Panel>
      </div>
      <div className="grid-2">
        <Panel title="Held for pickup" meta={held.data ? `${held.data.count}` : undefined} flush>
          {held.data?.results.length ? (
            <ul className="activity">{held.data.results.map((r) => (
              <li key={r.id} style={{ gridTemplateColumns: 'minmax(0,1fr) auto' }}>
                <span className="what">{r.book_title} <span>· {r.member_name} · {r.copy_barcode}</span></span>
                <span className="mono">Until {date(r.expires_at)}</span></li>))}</ul>
          ) : <p className="mono" style={{ padding: '14px 18px', margin: 0 }}>No books are on hold.</p>}
        </Panel>
        <Panel title="Recent desk activity" flush>
          {dash.data?.recent?.length ? (
            <ul className="activity">{dash.data.recent.slice(0, 8).map((e, i) => (
              <li key={i}><span className="mono">{datetime(e.at)}</span>
                <span className="what">{e.title} <span>· {e.kind === 'issued' ? 'issued to' : 'returned by'} {e.member}</span></span>
                <span className={`status ${e.kind === 'issued' ? 'neutral' : 'ok'}`}>{e.kind}</span></li>))}</ul>
          ) : <div className="dt-empty"><span className="serif">Quiet so far</span>Today’s loans and returns appear here.</div>}
        </Panel>
        <Panel title="The rules">
          <KV rows={[['Loan period', `${rules.loanDays} days`], ['Late fee', `${money(rules.perDay)} / day`], ['Fee cap', money(rules.cap)], ['Borrowing pauses at', money(rules.block)]]} />
        </Panel>
      </div>
    </>
  )
}
