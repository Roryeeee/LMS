export default function EmptyState({ title, children }) {
  return <div className="empty"><span className="serif">{title}</span>{children && <p>{children}</p>}</div>
}
