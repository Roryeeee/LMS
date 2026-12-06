import { useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { errMsg, useAuth } from '../../auth'
import { Button, Field, FieldCount } from '../../components/ui'
import AuthLayout from './AuthLayout'
import PasswordInput from './PasswordInput'

export default function Register() {
  const { register, isAuthed } = useAuth()
  const nav = useNavigate()
  const [f, setF] = useState({ first_name: '', last_name: '', email: '', password: '', confirm: '' })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const filled = [f.first_name, f.last_name, f.email, f.password, f.confirm].filter(Boolean).length

  if (isAuthed) return <Navigate to="/app" replace />

  const submit = async (e) => {
    e.preventDefault()
    if (f.password !== f.confirm) return setError('The two passwords do not match.')
    setBusy(true); setError('')
    try {
      await register({ first_name: f.first_name.trim(), last_name: f.last_name.trim(), email: f.email.trim(), password: f.password })
      nav('/app', { replace: true })
    } catch (err) { setError(errMsg(err)) } finally { setBusy(false) }
  }

  return (
    <AuthLayout eyebrow="Membership" title="Join the library." lede="Free, instant, and good at every branch. You can borrow as soon as a librarian has your name."
      aside={{ number: 'I', label: 'MEMBER', eyebrow: 'Free membership', title: 'Your name, on a loan.', text: 'Borrow for 14 days, get a reminder before it is due, and return to any desk.' }}
      footer={<span>Already a member? <Link to="/login">Sign in</Link></span>}>
      <form className="form" onSubmit={submit}>
        <div className="form-row">
          <Field label="First name"><input value={f.first_name} onChange={set('first_name')} autoComplete="given-name" required autoFocus /></Field>
          <Field label="Last name"><input value={f.last_name} onChange={set('last_name')} autoComplete="family-name" required /></Field>
        </div>
        <Field label="Email"><input type="email" value={f.email} onChange={set('email')} autoComplete="email" placeholder="name@example.com" required /></Field>
        <PasswordInput label="Password" value={f.password} onChange={(v) => setF({ ...f, password: v })} meter autoComplete="new-password" hint="At least 8 characters." />
        <PasswordInput label="Repeat password" value={f.confirm} onChange={(v) => setF({ ...f, confirm: v })} autoComplete="new-password" />
        {error && <p className="form-error" role="alert">{error}</p>}
        <div className="form-foot">
          <Button disabled={busy}>{busy ? 'Creating…' : 'Create my account'}</Button>
          <FieldCount filled={filled} total={5} />
        </div>
      </form>
    </AuthLayout>
  )
}
