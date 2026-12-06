const MAP = {
  available: ['ok', 'Available'], borrowed: ['neutral', 'Borrowed'], reserved: ['warn', 'Reserved'],
  in_maintenance: ['warn', 'In maintenance'], lost: ['bad', 'Lost'],
  active: ['neutral', 'On loan'], overdue: ['bad', 'Overdue'], returned: ['ok', 'Returned'],
  // reservation requests
  pending: ['warn', 'Pending'], approved: ['ok', 'Ready to collect'], collected: ['ok', 'Collected'],
  rejected: ['bad', 'Rejected'], cancelled: ['neutral', 'Cancelled'], expired: ['neutral', 'Expired'],
}
export default function StatusBadge({ status }) {
  const [tone, label] = MAP[status] ?? ['neutral', status]
  return <span className={`status ${tone}`}>{label}</span>
}
