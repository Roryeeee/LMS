const label = (k) => k.replace(/_/g, ' ').replace(/^./, (c) => c.toUpperCase())

/** Turn an axios error (DRF / our auth endpoints) into one readable sentence. */
export function errMsg(err, fallback = 'Something went wrong. Please try again.') {
  const d = err?.response?.data
  if (!err?.response) return 'Could not reach the server. Check your connection and try again.'
  if (!d || typeof d === 'string') return fallback
  if (d.detail) return d.detail
  const parts = Object.entries(d).map(([k, v]) => `${label(k)}: ${[].concat(v).join(' ')}`)
  return parts.join(' · ') || fallback
}
