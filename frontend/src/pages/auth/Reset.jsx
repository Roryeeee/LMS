import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { authApi, errMsg } from '../../auth'
import { Button, FieldCount } from '../../components/ui'
import AuthLayout from './AuthLayout'
import PasswordInput from './PasswordInput'

export default function Reset() {
  const [params] = useSearchParams()
  const token = params.get('token') ?? ''
  const [pw, setPw] = useState('')
  const [confirm, setConfirm] = useState('')
  const [error, setError] = useState('')
  const [done, setDone] = useState(false)
  const [busy, setBusy] = useState(false)

  const submit = async (e) => {
    e.preventDefault()
    if (pw !== confirm) return setError('The two passwords do not match.')
    setBusy(true); setError('')
    try { await authApi.post('/auth/reset/', { token, new_password: pw }); setDone(true) }
    catch (err) { setError(errMsg(err)) } finally { setBusy(false) }
  }

  return (
    <AuthLayout eyebrow="Password" title="Choose a new one." lede={done ? undefined : 'Pick something you have not used here before.'}
      aside={{ number: 'IV', label: 'NEW KEY', eyebrow: 'Almost there', title: 'One more step.', text: 'After this you will be signed out everywhere and can sign in fresh.' }}
      footer={<Link to="/login">← Back to sign in</Link>}>
      {!token ? (
        <p className="form-error" role="alert">This link is incomplete. <Link to="/forgot">Request a new one.</Link></p>
      ) : done ? (
        <><p className="form-note" role="status">Your password has been changed.</p><div style={{ marginTop: 24 }}><Button to="/login">Sign in</Button></div></>
      ) : (
        <form className="form" onSubmit={submit}>
          <PasswordInput label="New password" value={pw} onChange={setPw} meter autoComplete="new-password" hint="At least 8 characters." />
          <PasswordInput label="Repeat password" value={confirm} onChange={setConfirm} autoComplete="new-password" />
          {error && <p className="form-error" role="alert">{error} {/invalid|expired/i.test(error) && <Link to="/forgot">Request a new link.</Link>}</p>}
          <div className="form-foot">
            <Button disabled={busy}>{busy ? 'Saving…' : 'Save the password'}</Button>
            <FieldCount filled={(pw ? 1 : 0) + (confirm ? 1 : 0)} total={2} />
          </div>
        </form>
      )}
    </AuthLayout>
  )
}
