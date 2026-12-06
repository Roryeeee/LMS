export default function Skeletons({ n = 4 }) {
  return <div aria-busy="true" aria-label="Loading">{Array.from({ length: n }, (_, i) => <div key={i} className="skeleton" />)}</div>
}
