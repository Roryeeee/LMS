import { useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { api, errMsg } from '../../auth'
import { Button, Field } from '../../components/ui'
import { useToast } from '../../components/Toast'
import { ConfirmDialog, DataTable, Modal, PageHeader, Panel } from '../components'

export default function Branches() {
  const toast = useToast()
  const qc = useQueryClient()
  const [editing, setEditing] = useState(null) // {} for new, branch for edit
  const [form, setForm] = useState({ name: '', address: '' })
  const [removing, setRemoving] = useState(null)
  const [busy, setBusy] = useState(false)
  const branches = useQuery({ queryKey: ['staff-branches'], queryFn: () => api.get('/staff/branches/').then((r) => r.data) })
  const refresh = () => ['staff-branches', 'branches', 'stats'].forEach((k) => qc.invalidateQueries({ queryKey: [k] }))

  const openForm = (b = {}) => { setEditing(b); setForm({ name: b.name ?? '', address: b.address ?? '' }) }
  const save = async (e) => {
    e.preventDefault()
    setBusy(true)
    try {
      if (editing.id) await api.patch(`/staff/branches/${editing.id}/`, form); else await api.post('/staff/branches/', form)
      toast(editing.id ? 'Branch updated.' : 'Branch added.'); setEditing(null); refresh()
    } catch (err) { toast(errMsg(err), true) } finally { setBusy(false) }
  }
  const remove = async () => {
    setBusy(true)
    try { await api.delete(`/staff/branches/${removing.id}/`); toast(`${removing.name} removed.`); refresh() }
    catch (err) { toast(errMsg(err), true) } finally { setBusy(false); setRemoving(null) }
  }

  return (
    <>
      <PageHeader title="Branches" description="The places that hold copies. A branch can only be removed once it holds none."
        actions={<Button onClick={() => openForm()}>New branch</Button>} />
      <Panel flush>
        <DataTable loading={branches.isLoading} error={branches.isError} rows={branches.data} empty={{ title: 'No branches yet', text: 'Add one so copies have somewhere to live.' }}
          columns={[
            { key: 'name', header: 'Branch', sort: (b) => b.name.toLowerCase(), render: (b) => <span className="cell-title">{b.name}</span> },
            { key: 'address', header: 'Address', render: (b) => b.address || '—' },
            { key: 'copies', header: 'Copies', align: 'num', sort: (b) => b.copy_count, render: (b) => b.copy_count },
            { key: 'actions', header: '', align: 'num', render: (b) => (
              <span style={{ display: 'inline-flex', gap: 6 }}>
                <Button variant="ghost" arrow={false} onClick={() => openForm(b)}>Edit</Button>
                <Button variant="quiet" arrow={false} onClick={() => setRemoving(b)}>Delete</Button>
              </span>) },
          ]} />
      </Panel>

      <Modal open={!!editing} onClose={() => setEditing(null)} eyebrow={editing?.id ? 'Edit branch' : 'New branch'} title={editing?.id ? editing.name : 'Add a branch.'}>
        <form className="form" onSubmit={save}>
          <Field label="Name"><input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="e.g. Riverside" required autoFocus /></Field>
          <Field label="Address"><input value={form.address} onChange={(e) => setForm({ ...form, address: e.target.value })} placeholder="Optional" /></Field>
          <div className="modal-actions">
            <Button type="button" variant="ghost" arrow={false} onClick={() => setEditing(null)}>Cancel</Button>
            <Button disabled={busy}>{busy ? 'Saving…' : 'Save'}</Button>
          </div>
        </form>
      </Modal>
      <ConfirmDialog open={!!removing} danger title={`Delete ${removing?.name ?? 'branch'}?`} confirmLabel="Delete" busy={busy} onClose={() => setRemoving(null)} onConfirm={remove}>
        {removing?.copy_count > 0 ? `This branch still holds ${removing.copy_count} ${removing.copy_count === 1 ? 'copy' : 'copies'}, so it cannot be deleted yet.` : 'This cannot be undone.'}
      </ConfirmDialog>
    </>
  )
}
