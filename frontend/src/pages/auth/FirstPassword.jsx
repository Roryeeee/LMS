import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { errMsg, useAuth } from '../../auth'
import { Button, Field, FieldCount } from '../../components/ui'
import AuthLayout from './AuthLayout'
import PasswordInput from './PasswordInput'

/** Staff arrive here with the temporary password from their welcome email. */
export default function FirstPassword() {
  const { firstPassword } = useAuth()
  const nav = useNavigate()
  const [f, setF] = useState({ email: useLocation().state?.email ?? '', temp: '', pw: '', confirm: '' })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const submit = async (e) => {
    e.preventDefault()
    if (f.pw !== f.confirm) return setError('The two new passwords do not match.')
    setBusy(true); setError('')
    try {
      await firstPassword({ email: f.email.trim(), temp_password: f.temp, new_password: f.pw })
      nav('/app', { replace: true })
    } catch (err) { setError(errMsg(err)) } finally { setBusy(false) }
  }

  return (
    <AuthLayout eyebrow="First sign-in" title="Set your own password." lede="You signed in with a temporary password. Choose your own to continue. It is the last time you will need the emailed one."
      aside={{ number: 'V', label: 'STAFF', eyebrow: 'Welcome to the desk', title: 'Your key, not ours.', text: 'Once set, the temporary password stops working.' }}
      footer={<Link to="/login">← Back to sign in</Link>}>
      <form className="form" onSubmit={submit}>
        <Field label="Email"><input type="email" value={f.email} onChange={(e) => setF({ ...f, email: e.target.value })} autoComplete="username" required /></Field>
        <PasswordInput label="Temporary password" value={f.temp} onChange={(v) => setF({ ...f, temp: v })} autoComplete="off" hint="From your welcome email." />
        <PasswordInput label="New password" value={f.pw} onChange={(v) => setF({ ...f, pw: v })} meter autoComplete="new-password" hint="At least 8 characters." />
        <PasswordInput label="Repeat new password" value={f.confirm} onChange={(v) => setF({ ...f, confirm: v })} autoComplete="new-password" />
        {error && <p className="form-error" role="alert">{error}</p>}
        <div className="form-foot">
          <Button disabled={busy}>{busy ? 'Saving…' : 'Set it and sign in'}</Button>
          <FieldCount filled={[f.email, f.temp, f.pw, f.confirm].filter(Boolean).length} total={4} />
        </div>
      </form>
    </AuthLayout>
  )
}
