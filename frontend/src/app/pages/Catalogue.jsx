import { useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { api } from '../../auth'
import { Eyebrow } from '../../components/ui'
import CopyDots from '../../components/CopyDots'
import ReserveButton from '../../components/ReserveButton'
import StatusBadge from '../../components/StatusBadge'
import { DataTable, Drawer, KV, PageHeader, Pager, Panel, SearchInput, Select, Subhead, Toolbar, useDebounced } from '../components'

function BookDrawer({ id, onClose }) {
  const book = useQuery({ queryKey: ['book', id], enabled: !!id, queryFn: () => api.get(`/catalog/books/${id}/`).then((r) => r.data) })
  const copies = useQuery({ queryKey: ['copies', id], enabled: !!id, queryFn: () => api.get(`/catalog/books/${id}/copies/`).then((r) => r.data) })
  const b = book.data
  const byBranch = (copies.data ?? []).reduce((m, c) => ((m[c.branch_name] ??= []).push(c), m), {})
  return (
    <Drawer open={!!id} onClose={onClose} eyebrow={b?.genres.join(' · ') || 'Book'} title={b?.title ?? 'Loading…'}>
      {b && <>
        <p style={{ color: 'var(--ink)', marginBottom: 6 }}>{b.authors.join(', ')}</p>
        <p>{b.description || 'No description has been written for this title yet.'}</p>
        <div style={{ margin: '0 0 22px' }}><ReserveButton bookId={b.id} availableCopies={b.available_copies} /></div>
        <KV rows={[['ISBN', b.isbn], ['Published', b.published_year ?? '—'], ['Copies', b.total_copies ?? '—'], ['On the shelf', b.available_copies]]} />
        <Subhead>Where to find it</Subhead>
        {copies.isLoading ? <p className="mono">Loading…</p> : Object.keys(byBranch).length === 0 ? <p>No branch holds a copy yet.</p> :
          Object.entries(byBranch).map(([branch, list]) => (
            <Panel key={branch} title={branch} meta={`${list.length}`} flush>
              <DataTable rows={list} columns={[
                { key: 'barcode', header: 'Barcode', render: (c) => <span className="mono" style={{ color: 'var(--ink)' }}>{c.barcode}</span> },
                { key: 'notes', header: 'Condition', render: (c) => <span className="cell-sub" style={{ display: 'inline' }}>{c.condition_notes || '—'}</span> },
                { key: 'status', header: 'Status', align: 'num', render: (c) => <StatusBadge status={c.status} /> },
              ]} />
            </Panel>))}
      </>}
    </Drawer>
  )
}

export default function Catalogue() {
  const [sp, setSp] = useSearchParams()
  const [q, setQ] = useState(sp.get('q') ?? '')
  const [genre, setGenre] = useState('')
  const [page, setPage] = useState(1)
  const term = useDebounced(q.trim())
  const bookId = sp.get('book')

  const genres = useQuery({ queryKey: ['genres'], queryFn: () => api.get('/catalog/genres/').then((r) => r.data) })
  const books = useQuery({ queryKey: ['books', { term, genre, page }], placeholderData: (p) => p,
    queryFn: () => api.get('/catalog/books/', { params: { q: term, genre, page } }).then((r) => r.data) })

  const open = (id) => setSp((prev) => { const n = new URLSearchParams(prev); n.set('book', id); return n })
  const close = () => setSp((prev) => { const n = new URLSearchParams(prev); n.delete('book'); return n })

  return (
    <>
      <PageHeader title="Catalogue" description="Every title the library holds. Select a book to see its copies by branch." />
      <Panel flush>
        <Toolbar>
          <SearchInput value={q} onChange={(v) => { setQ(v); setPage(1) }} placeholder="Search title, author or keyword" />
          <Select label="Genre" value={genre} onChange={(v) => { setGenre(v); setPage(1) }}
            options={[{ value: '', label: 'All genres' }, ...(genres.data ?? []).map((g) => ({ value: g.name, label: g.name }))]} />
          <span className="mono tb-count">{books.data ? `${books.data.count} titles` : ''}</span>
        </Toolbar>
        <DataTable loading={books.isLoading} error={books.isError} rows={books.data?.results} onRowClick={(b) => open(b.id)}
          empty={{ title: 'Nothing on these shelves', text: 'Try a broader keyword or clear the genre filter.' }}
          columns={[
            { key: 'title', header: 'Title', sort: (b) => b.title.toLowerCase(), render: (b) => <><span className="cell-title">{b.title}</span><span className="cell-sub">{b.authors.join(', ')}</span></> },
            { key: 'genre', header: 'Genre', render: (b) => b.genres.join(', ') || '—' },
            { key: 'copies', header: 'Shelf', sort: (b) => b.available_copies, render: (b) => <span style={{ display: 'inline-flex', gap: 10, alignItems: 'center' }}><CopyDots available={b.available_copies} total={b.total_copies} /><span className="mono">{b.available_copies}/{b.total_copies ?? b.available_copies}</span></span> },
            { key: 'isbn', header: 'ISBN', align: 'num', render: (b) => <span className="mono">{b.isbn}</span> },
          ]} />
        <Pager page={page} count={books.data?.count} onPage={setPage} />
      </Panel>
      <BookDrawer id={bookId} onClose={close} />
    </>
  )
}
