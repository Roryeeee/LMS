export default function CopyDots({ available = 0, total }) {
  const t = Math.max(total ?? available, available)
  const shown = Math.min(t, 10)
  return (
    <span className="dots" role="img" aria-label={`${available} of ${t} copies available`}>
      {Array.from({ length: shown }, (_, i) => <span key={i} className={`dot${i < available ? ' on' : ''}`} />)}
    </span>
  )
}
