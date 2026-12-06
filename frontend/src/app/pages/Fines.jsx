import { date, money } from '../../format'
import { useMe, useMyLoans, useMyPayments, useRules } from '../../hooks'
import StatusBadge from '../../components/StatusBadge'
import Token from '../../components/Token'
import { DataTable, KV, PageHeader, Panel } from '../components'

export default function Fines() {
  const me = useMe().data
  const loans = useMyLoans()
  const rules = useRules()
  const payments = useMyPayments()
  const owed = Number(me?.outstanding_fines ?? 0)
  const fined = (loans.data?.results ?? []).filter((l) => Number(l.fine_amount) > 0)
  const paused = owed >= Number(rules.block)
  return (
    <>
      <PageHeader title="Fines" description="Late fees are added at midnight for each day a loan is overdue. Settle them at any branch desk." />
      <div className="grid-2">
        <Panel title="Breakdown" meta={`${fined.length} ${fined.length === 1 ? 'loan' : 'loans'}`} flush>
          <DataTable loading={loans.isLoading} rows={fined} empty={{ title: 'A clean record', text: 'No late fees on any of your loans.' }}
            columns={[
              { key: 'title', header: 'Title', render: (l) => <><span className="cell-title">{l.title}</span><span className="cell-sub">Due {date(l.due_date)}</span></> },
              { key: 'status', header: 'Status', render: (l) => <StatusBadge status={l.status} /> },
              { key: 'fine', header: 'Fine', align: 'num', render: (l) => money(l.fine_amount) },
            ]} />
        </Panel>
        <div>
          <Panel title="Balance">
            <div className="balance">
              <Token number={owed.toFixed(2)} label="OWED" ring="ICHANGU NARAYAN · LIBRARY · SETTLED AT ANY DESK ·" size={110} />
              <div><div className="stat-num">{money(owed)}</div><div className="mono">{owed === 0 ? 'Nothing owed' : paused ? 'Borrowing paused' : 'Outstanding'}</div></div>
            </div>
          </Panel>
          <Panel title="Payments" meta={`${payments.data?.results?.length ?? 0}`} flush>
            <DataTable loading={payments.isLoading} rows={payments.data?.results} skeletonRows={2} empty={{ title: 'No payments yet' }}
              columns={[
                { key: 'when', header: 'Date', render: (p) => date(p.created_at) },
                { key: 'kind', header: 'Type', render: (p) => <>{p.kind === 'waiver' ? 'Waived' : 'Paid'}{p.reason && <span className="cell-sub">{p.reason}</span>}</> },
                { key: 'amount', header: 'Amount', align: 'num', render: (p) => money(p.amount) },
              ]} />
          </Panel>
          <Panel title="The rules">
            <KV rows={[['Late fee', `${money(rules.perDay)} / day`], ['Cap per loan', money(rules.cap)], ['Borrowing pauses at', money(rules.block)]]} />
          </Panel>
        </div>
      </div>
    </>
  )
}
