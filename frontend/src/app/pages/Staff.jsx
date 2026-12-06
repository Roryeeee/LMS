import { useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { api, errMsg } from '../../auth'
import { pad } from '../../format'
import { Button, Field, FieldCount } from '../../components/ui'
import TokenCard from '../../components/TokenCard'
import { DataTable, Modal, PageHeader, Panel } from '../components'

const blank = { first_name: '', last_name: '', email: '' }

export default function Staff() {
  const qc = useQueryClient()
  const [open, setOpen] = useState(false)
  const [f, setF] = useState(blank)
  const [result, setResult] = useState(null)
  const [busy, setBusy] = useState(false)
  const staff = useQuery({ queryKey: ['staff'], queryFn: () => api.get('/staff/accounts/').then((r) => r.data) })
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const close = () => { setOpen(false); setResult(null); setF(blank) }

  const submit = async (e) => {
    e.preventDefault()
    setBusy(true)
    try { const p = (await api.post('/staff/accounts/', f)).data; setResult({ p }); qc.invalidateQueries({ queryKey: ['staff'] }) }
    catch (err) { setResult({ error: errMsg(err) }) } finally { setBusy(false) }
  }

  return (
    <>
      <PageHeader title="Staff" description="Librarians with access to the desk and these tools."
        actions={<Button onClick={() => setOpen(true)}>New librarian</Button>} />
      <Panel flush>
        <DataTable loading={staff.isLoading} error={staff.isError} rows={staff.data} empty={{ title: 'No librarians yet' }}
          columns={[
            { key: 'name', header: 'Name', sort: (s) => s.name.toLowerCase(), render: (s) => <><span className="cell-title">{s.name}</span><span className="cell-sub">{s.email}</span></> },
            { key: 'role', header: 'Role', render: () => 'Librarian' },
            { key: 'no', header: 'Staff no.', align: 'num', render: (s) => <span className="mono">{pad(s.id)}</span> },
          ]} />
      </Panel>

      <Modal open={open} onClose={close} eyebrow="Staff account" title="A new librarian.">
        {result?.p ? (
          <>
            <TokenCard eyebrow="Account token" number={pad(result.p.id)} label="STAFF NO." message={`${result.p.name} can now sign in. Their temporary password is on its way by email.`} foot={[result.p.email, 'Librarian']} />
            <div className="modal-actions"><Button onClick={close}>Done</Button></div>
          </>
        ) : (
          <form className="form" onSubmit={submit}>
            <p style={{ margin: 0, fontSize: '.9rem' }}>The account is created at once and the sign-in details are emailed in the background. They will be asked to choose their own password on first sign-in.</p>
            <div className="form-row">
              <Field label="First name"><input value={f.first_name} onChange={set('first_name')} required autoFocus /></Field>
              <Field label="Last name"><input value={f.last_name} onChange={set('last_name')} required /></Field>
            </div>
            <Field label="Work email"><input type="email" value={f.email} onChange={set('email')} placeholder="name@library.org" required /></Field>
            {result?.error && <p className="form-error" role="alert">{result.error}</p>}
            <div className="modal-actions">
              <FieldCount filled={Object.values(f).filter(Boolean).length} total={3} />
              <Button type="button" variant="ghost" arrow={false} onClick={close}>Cancel</Button>
              <Button disabled={busy}>{busy ? 'Creating…' : 'Create the account'}</Button>
            </div>
          </form>
        )}
      </Modal>
    </>
  )
}
