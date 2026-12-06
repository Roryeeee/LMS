import { useState } from 'react'
import { Link } from 'react-router-dom'
import { authApi, errMsg } from '../../auth'
import { Button, Field } from '../../components/ui'
import AuthLayout from './AuthLayout'

export default function Forgot() {
  const [email, setEmail] = useState('')
  const [sent, setSent] = useState(false)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const submit = async (e) => {
    e.preventDefault()
    setBusy(true); setError('')
    try { await authApi.post('/auth/forgot/', { email: email.trim() }); setSent(true) }
    catch (err) { setError(errMsg(err)) } finally { setBusy(false) }
  }

  return (
    <AuthLayout eyebrow="Password" title="Lost the key?" lede="Tell us your email and, if there is an account, we will send a link to choose a new password."
      aside={{ number: 'III', label: 'RESET', eyebrow: 'No harm done', title: 'A new password in a minute.', text: 'The link works once and expires after an hour.' }}
      footer={<Link to="/login">← Back to sign in</Link>}>
      {sent ? (
        <p className="form-note" role="status">If <strong>{email}</strong> has an account, a reset link is on its way. Check your inbox, and your spam folder too.</p>
      ) : (
        <form className="form" onSubmit={submit}>
          <Field label="Email"><input type="email" value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" placeholder="name@example.com" required autoFocus /></Field>
          {error && <p className="form-error" role="alert">{error}</p>}
          <div className="form-foot"><Button disabled={busy}>{busy ? 'Sending…' : 'Send the link'}</Button></div>
        </form>
      )}
    </AuthLayout>
  )
}
