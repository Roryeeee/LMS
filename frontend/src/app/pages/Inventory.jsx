import { useEffect, useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { api, errMsg } from '../../auth'
import { useToast } from '../../components/Toast'
import { DataTable, PageHeader, Pager, Panel, SearchInput, Select, Toolbar, useDebounced } from '../components'
import { STATUSES, settable } from './Books'

export default function Inventory() {
  const toast = useToast()
  const qc = useQueryClient()
  const [q, setQ] = useState('')
  const [status, setStatus] = useState('')
  const [branch, setBranch] = useState('')
  const [page, setPage] = useState(1)
  const term = useDebounced(q.trim())
  useEffect(() => setPage(1), [term, status, branch])

  const branches = useQuery({ queryKey: ['branches'], queryFn: () => api.get('/catalog/branches/').then((r) => r.data) })
  const copies = useQuery({ queryKey: ['inventory', { term, status, branch, page }], placeholderData: (p) => p,
    queryFn: () => api.get('/staff/copies/', { params: { q: term, status, branch, page } }).then((r) => r.data) })

  const change = (id, value) => api.patch(`/staff/copies/${id}/`, { status: value })
    .then(() => ['inventory', 'books', 'dashboard', 'stats'].forEach((k) => qc.invalidateQueries({ queryKey: [k] })))
    .catch((err) => toast(errMsg(err), true))

  return (
    <>
      <PageHeader title="Inventory" description="Every physical copy across every branch. Change a status inline." />
      <Panel flush>
        <Toolbar>
          <SearchInput value={q} onChange={setQ} placeholder="Search barcode or title" />
          <Select label="Status" value={status} onChange={setStatus} options={[{ value: '', label: 'Any status' }, ...STATUSES]} />
          <Select label="Branch" value={branch} onChange={setBranch} options={[{ value: '', label: 'All branches' }, ...(branches.data ?? []).map((b) => ({ value: b.id, label: b.name }))]} />
          <span className="mono tb-count">{copies.data ? `${copies.data.count} copies` : ''}</span>
        </Toolbar>
        <DataTable loading={copies.isLoading} error={copies.isError} rows={copies.data?.results} empty={{ title: 'No copies match', text: 'Adjust the filters, or add copies from the Books page.' }}
          columns={[
            { key: 'barcode', header: 'Barcode', sort: (c) => c.barcode, render: (c) => <span className="mono" style={{ color: 'var(--ink)' }}>{c.barcode}</span> },
            { key: 'title', header: 'Title', sort: (c) => c.book_title.toLowerCase(), render: (c) => <span className="cell-title">{c.book_title}</span> },
            { key: 'branch', header: 'Branch', sort: (c) => c.branch_name, render: (c) => c.branch_name },
            { key: 'notes', header: 'Condition', render: (c) => <span className="cell-sub" style={{ display: 'inline' }}>{c.condition_notes || '—'}</span> },
            { key: 'status', header: 'Status', align: 'num', render: (c) => (
              <select className="tb-select" aria-label={`Status of ${c.barcode}`} value={c.status} onChange={(e) => change(c.id, e.target.value)}>
                {settable(c.status).map((s) => <option key={s.value} value={s.value}>{s.label}</option>)}</select>) },
          ]} />
        <Pager page={page} count={copies.data?.count} onPage={setPage} />
      </Panel>
    </>
  )
}
