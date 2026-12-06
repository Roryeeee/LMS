import { useEffect, useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { api, errMsg } from '../../auth'
import { Button, Field, FieldCount } from '../../components/ui'
import CopyDots from '../../components/CopyDots'
import { useToast } from '../../components/Toast'
import StatusBadge from '../../components/StatusBadge'
import { DataTable, Drawer, Modal, PageHeader, Pager, Panel, SearchInput, Subhead, Tabs, Toolbar, useDebounced } from '../components'

export const STATUSES = [
  { value: 'available', label: 'Available' }, { value: 'borrowed', label: 'Borrowed' }, { value: 'reserved', label: 'Reserved' },
  { value: 'in_maintenance', label: 'In maintenance' }, { value: 'lost', label: 'Lost' },
]
/** Reserved is set by approving a request, never by hand. A reserved copy keeps its option only so the select can show it. */
export const settable = (current) => STATUSES.filter((s) => s.value !== 'reserved' || current === 'reserved')
const blank = { title: '', isbn: '', authors: '', genres: '', description: '', published_year: '' }
const list = (s) => s.split(',').map((x) => x.trim()).filter(Boolean)
const toForm = (b) => ({ title: b.title, isbn: b.isbn, authors: b.authors.join(', '), genres: b.genres.join(', '), description: b.description ?? '', published_year: b.published_year ?? '' })

function BookForm({ initial = blank, submitLabel, onSaved, onCancel }) {
  const toast = useToast()
  const [form, setForm] = useState(initial)
  const [busy, setBusy] = useState(false)
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })
  const submit = async (e) => {
    e.preventDefault()
    setBusy(true)
    const body = { ...form, authors: list(form.authors), genres: list(form.genres), published_year: form.published_year || null }
    try { onSaved(await onSubmit(body)) } catch (err) { toast(errMsg(err), true) } finally { setBusy(false) }
  }
  const onSubmit = (body) => (initial.id ? api.patch(`/staff/books/${initial.id}/`, body) : api.post('/staff/books/', body)).then((r) => r.data)
  return (
    <form className="form" onSubmit={submit}>
      <Field label="Title"><input value={form.title} onChange={set('title')} placeholder="As printed on the title page" required autoFocus /></Field>
      <div className="form-row">
        <Field label="ISBN"><input value={form.isbn} onChange={set('isbn')} required /></Field>
        <Field label="Year"><input type="number" value={form.published_year} onChange={set('published_year')} placeholder="1965" /></Field>
      </div>
      <Field label="Authors" hint="Separate several with commas. New ones are created."><input value={form.authors} onChange={set('authors')} required /></Field>
      <Field label="Genres" hint="Separate several with commas."><input value={form.genres} onChange={set('genres')} /></Field>
      <Field label="Description"><textarea rows={3} value={form.description} onChange={set('description')} /></Field>
      <div className="form-foot">
        <Button disabled={busy}>{busy ? 'Saving…' : submitLabel}</Button>
        {onCancel && <Button type="button" variant="quiet" arrow={false} onClick={onCancel}>Cancel</Button>}
        <FieldCount filled={[form.title, form.isbn, form.authors].filter(Boolean).length} total={3} />
      </div>
    </form>
  )
}

export function CopiesManager({ book }) {
  const toast = useToast()
  const qc = useQueryClient()
  const [c, setC] = useState({ barcode: '', branch: '', condition_notes: '' })
  const copies = useQuery({ queryKey: ['copies', String(book.id)], queryFn: () => api.get(`/catalog/books/${book.id}/copies/`).then((r) => r.data) })
  const branches = useQuery({ queryKey: ['branches'], queryFn: () => api.get('/catalog/branches/').then((r) => r.data) })
  const refresh = () => ['copies', 'books', 'stats', 'inventory', 'dashboard'].forEach((k) => qc.invalidateQueries({ queryKey: [k] }))

  const add = (e) => {
    e.preventDefault()
    api.post('/staff/copies/', { ...c, book: book.id })
      .then(() => { toast(`Copy ${c.barcode} added.`); setC({ ...c, barcode: '', condition_notes: '' }); refresh() })
      .catch((err) => toast(errMsg(err), true))
  }
  const setStatus = (id, status) => api.patch(`/staff/copies/${id}/`, { status }).then(refresh).catch((err) => toast(errMsg(err), true))

  return (
    <>
      <Panel flush>
        <DataTable rows={copies.data ?? []} loading={copies.isLoading} empty={{ title: 'No copies yet', text: 'Add the first one below.' }}
          columns={[
            { key: 'barcode', header: 'Barcode', render: (x) => <><span className="mono" style={{ color: 'var(--ink)' }}>{x.barcode}</span><span className="cell-sub">{x.branch_name}</span></> },
            { key: 'notes', header: 'Condition', render: (x) => <span className="cell-sub" style={{ display: 'inline' }}>{x.condition_notes || '—'}</span> },
            { key: 'status', header: 'Status', align: 'num', render: (x) => (
              <select className="tb-select" aria-label={`Status of ${x.barcode}`} value={x.status} onChange={(e) => setStatus(x.id, e.target.value)}>
                {settable(x.status).map((s) => <option key={s.value} value={s.value}>{s.label}</option>)}</select>) },
          ]} />
      </Panel>
      <Subhead>Add a copy</Subhead>
      <form className="form" onSubmit={add}>
        <div className="form-row">
          <Field label="Barcode"><input value={c.barcode} onChange={(e) => setC({ ...c, barcode: e.target.value })} placeholder="e.g. C-0042" required /></Field>
          <Field label="Branch">
            <select value={c.branch} onChange={(e) => setC({ ...c, branch: e.target.value })} required>
              <option value="">Choose…</option>{branches.data?.map((b) => <option key={b.id} value={b.id}>{b.name}</option>)}</select>
          </Field>
        </div>
        <Field label="Condition notes"><input value={c.condition_notes} onChange={(e) => setC({ ...c, condition_notes: e.target.value })} placeholder="Spine creased, otherwise fine" /></Field>
        {branches.data?.length === 0 && <p className="form-error">No branches yet. Add one under Administration → Branches.</p>}
        <div className="form-foot"><Button>Add the copy</Button></div>
      </form>
    </>
  )
}

function BookEditor({ book, tab, setTab, onClose, onSaved }) {
  const qc = useQueryClient()
  const toast = useToast()
  return (
    <Drawer open={!!book} onClose={onClose} eyebrow="Edit title" title={book?.title ?? ''}>
      {book && <>
        <Tabs value={tab} onChange={setTab} tabs={[{ id: 'details', label: 'Details' }, { id: 'copies', label: 'Copies' }]} />
        {tab === 'details'
          ? <BookForm key={book.id} initial={{ ...toForm(book), id: book.id }} submitLabel="Save the changes"
            onSaved={(b) => { toast('Changes saved.'); ['books', 'book', 'stats'].forEach((k) => qc.invalidateQueries({ queryKey: [k] })); onSaved(b) }} />
          : <CopiesManager book={book} />}
      </>}
    </Drawer>
  )
}

export default function Books() {
  const toast = useToast()
  const qc = useQueryClient()
  const [q, setQ] = useState('')
  const [page, setPage] = useState(1)
  const [creating, setCreating] = useState(false)
  const [editing, setEditing] = useState(null)
  const [tab, setTab] = useState('details')
  const term = useDebounced(q.trim())
  useEffect(() => setPage(1), [term])

  const books = useQuery({ queryKey: ['books', { term, page, staff: true }], placeholderData: (p) => p,
    queryFn: () => api.get('/catalog/books/', { params: { q: term, page } }).then((r) => r.data) })
  const invalidate = () => ['books', 'stats'].forEach((k) => qc.invalidateQueries({ queryKey: [k] }))

  return (
    <>
      <PageHeader title="Books" description="Describe a title once, then add its physical copies."
        actions={<Button onClick={() => setCreating(true)}>New book</Button>} />
      <Panel flush>
        <Toolbar>
          <SearchInput value={q} onChange={setQ} placeholder="Search title, author or keyword" />
          <span className="mono tb-count">{books.data ? `${books.data.count} titles` : ''}</span>
        </Toolbar>
        <DataTable loading={books.isLoading} error={books.isError} rows={books.data?.results} onRowClick={(b) => { setEditing(b); setTab('details') }}
          empty={{ title: 'No titles found' }}
          columns={[
            { key: 'title', header: 'Title', sort: (b) => b.title.toLowerCase(), render: (b) => <><span className="cell-title">{b.title}</span><span className="cell-sub">{b.authors.join(', ')}</span></> },
            { key: 'genre', header: 'Genre', render: (b) => b.genres.join(', ') || '—' },
            { key: 'copies', header: 'Copies', sort: (b) => b.total_copies ?? 0, render: (b) => <span style={{ display: 'inline-flex', gap: 10, alignItems: 'center' }}><CopyDots available={b.available_copies} total={b.total_copies} /><span className="mono">{b.available_copies}/{b.total_copies ?? 0}</span></span> },
            { key: 'isbn', header: 'ISBN', align: 'num', render: (b) => <span className="mono">{b.isbn}</span> },
          ]} />
        <Pager page={page} count={books.data?.count} onPage={setPage} />
      </Panel>

      <Modal open={creating} onClose={() => setCreating(false)} eyebrow="New title" title="Add to the stacks.">
        <BookForm submitLabel="Add the title" onCancel={() => setCreating(false)}
          onSaved={(b) => { toast('Title added. Now add its copies.'); invalidate(); setCreating(false); setEditing({ ...b, total_copies: 0, available_copies: 0 }); setTab('copies') }} />
      </Modal>
      <BookEditor book={editing} tab={tab} setTab={setTab} onClose={() => setEditing(null)} onSaved={(b) => setEditing((e) => ({ ...e, ...b }))} />
    </>
  )
}
