import { useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { useQueryClient } from '@tanstack/react-query'
import { api, errMsg, useAuth } from '../auth'
import { date } from '../format'
import { useMyReservations } from '../hooks'
import { Button } from './ui'
import { useToast } from './Toast'

/** Ask the library to hold a book. Shows the member's current request instead, if there is one. */
export default function ReserveButton({ bookId, availableCopies }) {
  const { isAuthed, hasRole } = useAuth()
  const loc = useLocation()
  const toast = useToast()
  const qc = useQueryClient()
  const [busy, setBusy] = useState(false)
  const mine = useMyReservations('active')
  const active = mine.data?.results.find((r) => r.book === bookId)

  if (!isAuthed) return <Button to={`/login?next=${encodeURIComponent(loc.pathname + loc.search)}`} variant="ghost">Sign in to reserve</Button>
  if (!hasRole('member')) return null

  if (active) {
    return (
      <p className="mono" style={{ margin: 0 }} role="status">
        <span className={`status ${active.status === 'approved' ? 'ok' : 'warn'}`}>
          {active.status === 'approved' ? `Ready to collect until ${date(active.expires_at)}` : 'Requested, waiting for a librarian'}
        </span>{' '}
        <Link to="/app/reservations">View</Link>
      </p>
    )
  }

  const request = async () => {
    setBusy(true)
    try {
      await api.post('/me/reservations/', { book: bookId })
      toast('Requested. A librarian will review it and you will get an email.')
      qc.invalidateQueries({ queryKey: ['myreservations'] })
    } catch (e) { toast(errMsg(e), true) } finally { setBusy(false) }
  }
  return (
    <span style={{ display: 'inline-flex', alignItems: 'center', gap: 14, flexWrap: 'wrap' }}>
      <Button onClick={request} disabled={busy}>{busy ? 'Requesting…' : 'Request to reserve'}</Button>
      {availableCopies === 0 && <span className="mono">None on the shelf. You will be in the queue.</span>}
    </span>
  )
}
