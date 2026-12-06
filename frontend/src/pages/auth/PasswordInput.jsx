import { useState } from 'react'
import { Field } from '../../components/ui'

const strength = (p) => [p.length >= 8, /[A-Z]/.test(p) && /[a-z]/.test(p), /\d/.test(p), /[^A-Za-z0-9]/.test(p) || p.length >= 14].filter(Boolean).length

/** Password field with a show/hide toggle and an optional strength meter. */
export default function PasswordInput({ label = 'Password', value, onChange, meter = false, autoComplete = 'current-password', hint, id }) {
  const [show, setShow] = useState(false)
  const s = strength(value)
  return (
    <div>
      <Field label={label} hint={hint}>
        <span style={{ position: 'relative', display: 'block' }}>
          <input id={id} type={show ? 'text' : 'password'} value={value} onChange={(e) => onChange(e.target.value)} autoComplete={autoComplete} required
            style={{ paddingRight: 56 }} />
          <button type="button" className="btn quiet no-arrow" onClick={() => setShow(!show)} aria-pressed={show}
            style={{ position: 'absolute', right: 0, top: 4, height: 28, fontFamily: 'var(--mono)', fontSize: '.68rem', letterSpacing: '.1em', textTransform: 'uppercase' }}>
            {show ? 'Hide' : 'Show'}
          </button>
        </span>
      </Field>
      {meter && value && <div className="pw-meter" aria-hidden="true">{[1, 2, 3, 4].map((i) => <span key={i} className={i <= s ? 'on' : ''} />)}</div>}
    </div>
  )
}
