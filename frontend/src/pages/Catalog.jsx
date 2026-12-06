import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { api, useAuth } from '../auth'
import { money, pad, roman } from '../format'
import { useRules, useStats } from '../hooks'
import { Float, Reveal, SplitText, Tilt } from '../motion'
import { Accordion, Button, Chips, Eyebrow, Field, Ledger, LedgerRow, Meander, SectionHead, Stats } from '../components/ui'
import CopyDots from '../components/CopyDots'
import EmptyState from '../components/EmptyState'
import Skeletons from '../components/Skeletons'
import Stamp from '../components/Stamp'
import Token from '../components/Token'

const blank = { q: '', author: '', genre: '' }

export default function Catalog() {
  const { isAuthed } = useAuth()
  const stats = useStats().data
  const rules = useRules()
  const [f, setF] = useState(blank)
  const [applied, setApplied] = useState(blank)
  const [page, setPage] = useState(1)
  const books = useQuery({ queryKey: ['books', applied, page], queryFn: () => api.get('/catalog/books/', { params: { ...applied, page } }).then((r) => r.data), placeholderData: (prev) => prev })
  const genres = useQuery({ queryKey: ['genres'], queryFn: () => api.get('/catalog/genres/').then((r) => r.data) })
  const popular = useQuery({ queryKey: ['popular', applied.q], queryFn: () => api.get('/catalog/popular-searches/').then((r) => r.data) })

  const run = (next) => { setF(next); setApplied(next); setPage(1) }
  const toSearch = () => document.getElementById('search')?.scrollIntoView({ behavior: 'smooth' })
  const featured = books.data?.results.slice(0, 2) ?? []
  const pages = books.data ? Math.max(1, Math.ceil(books.data.count / 20)) : 1
  const filtered = applied.q || applied.author || applied.genre

  return (
    <>
      <section className="hero">
        <div className="wrap">
          <div className="hero-grid">
            <div>
              <Eyebrow>The catalogue · {stats?.branches ?? '—'} {stats?.branches === 1 ? 'branch' : 'branches'}</Eyebrow>
              <h1><SplitText text="The Stacks." /></h1>
              <Reveal delay={0.35}>
                <p className="lede">Every book the library holds, across every branch. Search by title, author or genre, see what is on the shelf right now, and borrow at any desk for {rules.loanDays} days.</p>
                <div className="hero-actions">
                  <Button onClick={toSearch}>Search the catalogue</Button>
                  {isAuthed
                    ? <Button to="/app" variant="ghost" arrow={false}>Open the app</Button>
                    : <Button to="/register" variant="ghost" arrow={false}>Become a member</Button>}
                </div>
              </Reveal>
            </div>
            <div className="hero-art" aria-hidden="true">
              <Float className="art-piece" style={{ left: '24%', top: '6%' }} parallax={-30} distance={6} duration={8}>
                <Tilt><Token number={stats ? pad(stats.titles) : '000'} label="TITLES" size={300} /></Tilt>
              </Float>
              {featured[0] && (
                <Float className="art-piece" style={{ left: '0%', top: '0%' }} parallax={60} delay={0.6}>
                  <Stamp title={featured[0].title} genre={featured[0].genres[0]} meta={featured[0].authors[0]} value="No. 001" rotate={-7} width={128} />
                </Float>)}
              {featured[1] && (
                <Float className="art-piece" style={{ right: '0%', bottom: '2%' }} parallax={90} delay={1.2} duration={7}>
                  <Stamp title={featured[1].title} genre={featured[1].genres[0]} meta={featured[1].authors[0]} value="No. 002" rotate={6} width={120} />
                </Float>)}
            </div>
          </div>
          <Stats items={[
            { label: 'Titles', value: stats?.titles ?? '—' },
            { label: 'Copies', value: stats?.copies ?? '—' },
            { label: 'On the shelf', value: stats?.available ?? '—' },
            { label: 'Genres', value: stats?.genres ?? '—' },
            { label: 'Loan period', value: `${rules.loanDays} days` },
          ]} />
        </div>
      </section>

      <section className="band" id="search">
        <div className="wrap">
          <SectionHead eyebrow="Index" title="Every title, one ledger."
            aside="The count is live: a copy leaves the shelf the moment it is checked out and comes back the moment it is returned." />
          <Reveal>
            <form className="form" role="search" onSubmit={(e) => { e.preventDefault(); run(f) }}>
              <div className="field search-field">
                <label className="label" htmlFor="q">Keyword</label>
                <input id="q" value={f.q} onChange={(e) => setF({ ...f, q: e.target.value })} placeholder="A title, a subject, a half-remembered phrase" />
              </div>
              <div className="form-row">
                <Field label="Author"><input value={f.author} onChange={(e) => setF({ ...f, author: e.target.value })} placeholder="Surname will do" /></Field>
                <div className="form-foot" style={{ alignSelf: 'end' }}>
                  <Button type="submit">Search</Button>
                  {filtered && <Button type="button" variant="quiet" arrow={false} onClick={() => run(blank)}>Clear all</Button>}
                </div>
              </div>
              {genres.data?.length > 0 && (
                <Chips label="Genre" value={f.genre} onChange={(g) => run({ ...f, genre: g })}
                  options={[{ value: '', label: 'All' }, ...genres.data.map((g) => ({ value: g.name, label: g.name }))]} />)}
              {popular.data?.length > 0 && (
                <div className="field"><span className="label">Popular searches</span>
                  <div className="chips">{popular.data.map((p) => (
                    <button type="button" key={p.query} className="chip" aria-pressed={applied.q === p.query} onClick={() => run({ ...f, q: p.query })}>{p.query}</button>))}</div>
                </div>)}
            </form>
          </Reveal>

          <div className="results-head">
            <span className="mono">{books.data ? `${books.data.count} ${books.data.count === 1 ? 'title' : 'titles'}` : 'Loading'}</span>
            {pages > 1 && <span className="mono">Page {page} of {pages}</span>}
          </div>
          {books.isLoading ? <Skeletons /> : books.isError
            ? <EmptyState title="The catalogue is unavailable">Please try again in a moment.</EmptyState>
            : books.data.results.length === 0
              ? <EmptyState title="Nothing on these shelves">Try a broader keyword, or clear the filters.</EmptyState>
              : <Ledger key={`${JSON.stringify(applied)}-${page}`}>
                {books.data.results.map((b, i) => (
                  <LedgerRow key={b.id} to={`/books/${b.id}`} num={roman((page - 1) * 20 + i + 1)} title={b.title}
                    sub={`${b.authors.join(', ')}${b.published_year ? ` · ${b.published_year}` : ''}`}
                    body={<span style={{ display: 'flex', alignItems: 'center', gap: 12, flexWrap: 'wrap' }}>
                      <span>{b.genres.join(', ') || 'Uncategorised'}</span><CopyDots available={b.available_copies} total={b.total_copies} /></span>}
                    meta={b.total_copies === 0 ? 'No copies' : `${b.available_copies} / ${b.total_copies ?? b.available_copies} in`} />))}
              </Ledger>}
          {pages > 1 && (
            <div className="pager">
              <Button variant="ghost" arrow={false} disabled={page <= 1} onClick={() => setPage(page - 1)}>← Previous</Button>
              <Button variant="ghost" arrow={false} disabled={page >= pages} onClick={() => setPage(page + 1)}>Next →</Button>
            </div>)}
        </div>
      </section>

      <Meander />
      <section className="band band--dark" id="borrowing">
        <div className="wrap center">
          <Reveal><Eyebrow>How borrowing works</Eyebrow>
            <h2 style={{ marginTop: 14 }}>Every loan is numbered.</h2>
            <p style={{ marginTop: 14, fontSize: '.9rem' }}>When a librarian issues a book, the loan is logged in your name with a number and a due date. You will find every one of them in your ledger.</p></Reveal>
          <div className="coin-grid">
            <Reveal className="coin-side left" delay={0.1}>
              <div><span className="serif">{rules.loanDays} days</span><p>Every loan, every title. Long enough to finish, short enough to share.</p></div>
              <div><span className="serif">48 hours</span><p>Before a book is due, we email you a reminder.</p></div>
            </Reveal>
            <Reveal delay={0.2}><Tilt><Token number={pad(rules.loanDays, 2)} label="DAYS" size={300} /></Tilt></Reveal>
            <Reveal className="coin-side" delay={0.3}>
              <div><span className="serif">{money(rules.perDay)} a day</span><p>Late fee per loan, counted at midnight, capped at {money(rules.cap)}.</p></div>
              <div><span className="serif">{money(rules.block)}</span><p>Outstanding balance at which borrowing pauses until it is settled.</p></div>
            </Reveal>
          </div>
        </div>
      </section>
      <Meander />

      <section className="band" id="questions">
        <div className="wrap split">
          <Reveal>
            <Eyebrow>Questions</Eyebrow>
            <h2 style={{ margin: '14px 0 16px' }}>Before you borrow.</h2>
            <p>Still unsure? Ask at any branch desk. Every question is answered by a person.</p>
          </Reveal>
          <Reveal delay={0.1}>
            <Accordion items={[
              { q: 'Who can borrow?', a: 'Anyone with a free membership. Sign up online in under a minute, then give your name or email at any desk.' },
              { q: 'How long can I keep a book?', a: `${rules.loanDays} days. We email you a reminder 48 hours before it is due.` },
              { q: 'What happens if I am late?', a: `A fee of ${money(rules.perDay)} a day is added at midnight, up to ${money(rules.cap)} per loan. Borrowing pauses once your balance reaches ${money(rules.block)}.` },
              { q: 'How many books can I have at once?', a: 'Up to five at a time, unless a librarian has set a different limit for your account.' },
              { q: 'Can I return a book to any branch?', a: 'Yes. Any desk can take a return, and the copy is back in the catalogue straight away.' },
              { q: 'How do I change my password?', a: 'Choose Account in the header once signed in, or use “Forgot password” on the sign-in page.' },
            ]} />
          </Reveal>
        </div>
      </section>
    </>
  )
}
