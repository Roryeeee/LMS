const amount = new Intl.NumberFormat('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
/** Nepali rupees, e.g. Rs 1,250.00 */
export const money = (v) => `Rs ${amount.format(Number(v || 0))}`
export const date = (d) => d ? new Date(d).toLocaleDateString('en-GB').replaceAll('/', '.') : '—'
export const pad = (n, w = 3) => String(n ?? 0).padStart(w, '0')
export function roman(n) {
  const map = [[1000, 'M'], [900, 'CM'], [500, 'D'], [400, 'CD'], [100, 'C'], [90, 'XC'], [50, 'L'], [40, 'XL'], [10, 'X'], [9, 'IX'], [5, 'V'], [4, 'IV'], [1, 'I']]
  let out = ''
  for (const [v, s] of map) while (n >= v) { out += s; n -= v }
  return out
}
export const daysBetween = (a, b) => Math.floor((new Date(b) - new Date(a)) / 86_400_000)
export const datetime = (d) => d ? new Date(d).toLocaleString('en-GB', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' }) : '—'
export const hoursLeft = (d) => (new Date(d) - Date.now()) / 36e5
export const dueLabel = (l) => {
  const dd = daysBetween(new Date(), l.due_date)
  if (l.returned_at) return 'Returned'
  if (l.status === 'overdue' || dd < 0) return `${Math.abs(dd)} ${Math.abs(dd) === 1 ? 'day' : 'days'} late`
  if (dd === 0) return 'Due today'
  return `${dd} ${dd === 1 ? 'day' : 'days'} left`
}
