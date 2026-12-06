import { spineColor } from './genreColor'

/** Perforated "ex libris" stamp for a book. */
export default function Stamp({ title, meta, value, genre, width = 150, rotate = 0 }) {
  return (
    <div className="stamp" style={{ '--w': `${width}px`, '--spine': spineColor(genre), transform: `rotate(${rotate}deg)` }}>
      <div className="stamp-inner">
        {value && <span className="stamp-value">{value}</span>}
        <div className="stamp-title">{title}</div>
        {meta && <div className="stamp-meta">{meta}</div>}
      </div>
    </div>
  )
}
