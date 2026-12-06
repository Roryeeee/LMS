import { useState } from 'react'
import { Link, Navigate, useLocation, useNavigate, useSearchParams } from 'react-router-dom'
import { errMsg, useAuth } from '../../auth'
import { Button, Field, FieldCount } from '../../components/ui'
import AuthLayout from './AuthLayout'
import PasswordInput from './PasswordInput'

export default function Login() {
  const { login, isAuthed } = useAuth()
  const nav = useNavigate()
  const [params] = useSearchParams()
  const state = useLocation().state
  const [email, setEmail] = useState(state?.email ?? '')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const next = params.get('next')?.startsWith('/') ? params.get('next') : '/app'

  if (isAuthed) return <Navigate to={next} replace />

  const submit = async (e) => {
    e.preventDefault()
    setBusy(true); setError('')
    try {
      await login(email.trim(), password)
      nav(next, { replace: true })
    } catch (err) {
      if (err.response?.data?.code === 'password_change_required') nav('/first-password', { state: { email: email.trim() } })
      else setError(errMsg(err))
    } finally { setBusy(false) }
  }

  return (
    <AuthLayout eyebrow="Sign in" title="Welcome back." lede="Sign in to see your loans, or to open the desk if you work here."
      aside={{ number: 'II', label: 'RETURNING', eyebrow: 'Members & staff', title: 'Every loan, in one ledger.', text: 'Your books, due dates and balance, waiting where you left them.' }}
      footer={<><Link to="/forgot">Forgot your password?</Link><span>New here? <Link to="/register">Become a member</Link></span></>}>
      <form className="form" onSubmit={submit}>
        <Field label="Email"><input type="email" value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="username" placeholder="name@example.com" required autoFocus /></Field>
        <PasswordInput value={password} onChange={setPassword} />
        {error && <p className="form-error" role="alert">{error}</p>}
        <div className="form-foot">
          <Button disabled={busy}>{busy ? 'Signing in…' : 'Sign in'}</Button>
          <FieldCount filled={(email ? 1 : 0) + (password ? 1 : 0)} total={2} />
        </div>
      </form>
    </AuthLayout>
  )
}
