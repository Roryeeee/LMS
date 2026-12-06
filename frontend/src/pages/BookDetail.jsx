import { Link, useParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { api } from '../auth'
import { pad, roman } from '../format'
import { Float, Reveal, SplitText, Tilt } from '../motion'
import { Eyebrow, Ledger, LedgerRow, SectionHead, Stats } from '../components/ui'
import EmptyState from '../components/EmptyState'
import Skeletons from '../components/Skeletons'
import Stamp from '../components/Stamp'
import ReserveButton from '../components/ReserveButton'
import StatusBadge from '../components/StatusBadge'
import Token from '../components/Token'

export default function BookDetail() {
  const { id } = useParams()
  const book = useQuery({ queryKey: ['book', id], queryFn: () => api.get(`/catalog/books/${id}/`).then((r) => r.data) })
  const copies = useQuery({ queryKey: ['copies', id], queryFn: () => api.get(`/catalog/books/${id}/copies/`).then((r) => r.data) })

  if (book.isLoading) return <section className="hero"><div className="wrap"><Skeletons n={3} /></div></section>
  if (book.isError) return (
    <section className="hero"><div className="wrap"><EmptyState title="This title is not in the catalogue"><Link to="/">Back to the catalogue</Link></EmptyState></div></section>)

  const b = book.data
  const list = copies.data ?? []
  const branches = new Set(list.map((c) => c.branch_name)).size
  return (
    <>
      <section className="hero">
        <div className="wrap">
          <Link to="/" className="mono back-link">← Catalogue</Link>
          <div className="hero-grid">
            <div>
              <Eyebrow>{b.genres.join(' · ') || 'Uncategorised'}</Eyebrow>
              <h1 style={b.title.length > 22 ? { fontSize: 'clamp(2.4rem, 5.5vw, 4.4rem)' } : undefined}><SplitText text={b.title} /></h1>
              <Reveal delay={0.3}>
                <p className="lede" style={{ color: 'var(--ink)' }}>{b.authors.join(', ')}</p>
                <p>{b.description || 'No description has been written for this title yet.'}</p>
                <div className="hero-actions"><ReserveButton bookId={b.id} availableCopies={b.available_copies} /></div>
              </Reveal>
            </div>
            <div className="hero-art" aria-hidden="true">
              <Float className="art-piece" style={{ left: '8%', top: '4%' }} parallax={40}>
                <Stamp title={b.title} genre={b.genres[0]} meta={b.authors[0]} value={b.published_year ?? ''} rotate={-4} width={220} />
              </Float>
              <Float className="art-piece" style={{ right: '2%', bottom: '0%' }} parallax={-20} delay={0.8} duration={7}>
                <Tilt><Token number={pad(b.available_copies, 2)} label="ON SHELF" size={170} /></Tilt>
              </Float>
            </div>
          </div>
          <Stats items={[
            { label: 'ISBN', value: b.isbn },
            { label: 'Published', value: b.published_year ?? '—', format: (v) => String(Math.round(v)) },
            { label: 'Copies', value: b.total_copies ?? list.length },
            { label: 'On the shelf', value: b.available_copies },
            { label: 'Branches', value: branches },
          ]} />
        </div>
      </section>

      <section className="band">
        <div className="wrap">
          <SectionHead eyebrow="Holdings" title="Where to find it." aside="Each physical copy, where it lives and whether it is on the shelf today." />
          {copies.isLoading ? <Skeletons n={2} /> : list.length === 0
            ? <EmptyState title="No physical copies">This title is catalogued, but no branch holds a copy yet.</EmptyState>
            : <Ledger>{list.map((c, i) => (
              <LedgerRow key={c.id} num={roman(i + 1)} title={c.branch_name} sub={`Barcode ${c.barcode}`}
                body={c.condition_notes || 'No condition notes.'} meta={<StatusBadge status={c.status} />} />))}</Ledger>}
        </div>
      </section>
    </>
  )
}
