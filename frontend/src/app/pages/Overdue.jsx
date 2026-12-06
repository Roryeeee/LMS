import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { api } from '../../auth'
import { date, daysBetween, money } from '../../format'
import { Kpis, DataTable, PageHeader, Pager, Panel } from '../components'

export default function Overdue() {
  const nav = useNavigate()
  const [page, setPage] = useState(1)
  const { data, isLoading, isError } = useQuery({ queryKey: ['overdue', page], placeholderData: (p) => p,
    queryFn: () => api.get('/staff/overdue/', { params: { page } }).then((r) => r.data) })
  const rows = data?.results ?? []
  const total = rows.reduce((s, l) => s + Number(l.fine_amount), 0)
  const oldest = rows.length ? Math.max(...rows.map((l) => daysBetween(l.due_date, new Date()))) : 0
  return (
    <>
      <PageHeader title="Overdue" description="Loans past their due date, oldest first. Fees are recalculated every night at midnight. Select a row to open the member." />
      <Kpis items={[
        { label: 'Overdue loans', value: data?.count ?? 0, tone: data?.count ? 'alert' : undefined },
        { label: 'Fees on this page', value: total, format: money },
        { label: 'Oldest', value: `${oldest} days` },
      ]} />
      <Panel flush>
        <DataTable loading={isLoading} error={isError} rows={rows} onRowClick={(l) => nav(`/app/members?member=${l.member}`)}
          empty={{ title: 'All caught up', text: 'No loans are overdue right now.' }}
          columns={[
            { key: 'title', header: 'Title', sort: (l) => l.title.toLowerCase(), render: (l) => <><span className="cell-title">{l.title}</span><span className="cell-sub">{l.barcode}</span></> },
            { key: 'member', header: 'Member', render: (l) => l.member_email },
            { key: 'due', header: 'Due', sort: (l) => l.due_date, render: (l) => date(l.due_date) },
            { key: 'late', header: 'Days late', align: 'num', sort: (l) => daysBetween(l.due_date, new Date()), render: (l) => daysBetween(l.due_date, new Date()) },
            { key: 'fine', header: 'Fine', align: 'num', sort: (l) => Number(l.fine_amount), render: (l) => money(l.fine_amount) },
          ]} />
        <Pager page={page} count={data?.count} onPage={setPage} />
      </Panel>
    </>
  )
}
