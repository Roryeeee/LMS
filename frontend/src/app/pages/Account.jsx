import { useState } from 'react'
import { api, errMsg, useAuth } from '../../auth'
import { Button, FieldCount } from '../../components/ui'
import { useToast } from '../../components/Toast'
import PasswordInput from '../../pages/auth/PasswordInput'
import { KV, PageHeader, Panel } from '../components'

export default function Account() {
  const { user, isLibrarian } = useAuth()
  const toast = useToast()
  const [f, setF] = useState({ current: '', next: '', confirm: '' })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const submit = async (e) => {
    e.preventDefault()
    if (f.next !== f.confirm) return setError('The two new passwords do not match.')
    setBusy(true); setError('')
    try {
      await api.post('/auth/change-password/', { current_password: f.current, new_password: f.next })
      toast('Password changed.'); setF({ current: '', next: '', confirm: '' })
    } catch (err) { setError(errMsg(err)) } finally { setBusy(false) }
  }

  return (
    <>
      <PageHeader title="Account" description="Your details and password." />
      <div className="grid-even">
        <Panel title="Profile">
          <KV rows={[['Name', user.name], ['Email', user.email], ['Role', isLibrarian ? 'Librarian' : 'Member'], ['Loan limit', user.max_active_loans]]} />
        </Panel>
        <Panel title="Change password">
          <form className="form" onSubmit={submit}>
            <PasswordInput label="Current password" value={f.current} onChange={(v) => setF({ ...f, current: v })} />
            <PasswordInput label="New password" value={f.next} onChange={(v) => setF({ ...f, next: v })} meter autoComplete="new-password" hint="At least 8 characters." />
            <PasswordInput label="Repeat new password" value={f.confirm} onChange={(v) => setF({ ...f, confirm: v })} autoComplete="new-password" />
            {error && <p className="form-error" role="alert">{error}</p>}
            <div className="form-foot">
              <Button disabled={busy}>{busy ? 'Saving…' : 'Change password'}</Button>
              <FieldCount filled={[f.current, f.next, f.confirm].filter(Boolean).length} total={3} />
            </div>
          </form>
        </Panel>
      </div>
    </>
  )
}
