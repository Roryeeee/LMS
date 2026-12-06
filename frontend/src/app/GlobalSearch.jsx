import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { api, useAuth } from '../auth'
import { useDebounced } from './components'

/** Top-bar search: books for everyone, members too for librarians. Press / to focus. */
export default function GlobalSearch() {
  const { isLibrarian } = useAuth()
  const nav = useNavigate()
  const [q, setQ] = useState('')
  const [open, setOpen] = useState(false)
  const box = useRef(null)
  const input = useRef(null)
  const term = useDebounced(q.trim(), 250)
  const enabled = term.length >= 2

  const books = useQuery({ queryKey: ['gs-books', term], enabled, queryFn: () => api.get('/catalog/books/', { params: { q: term } }).then((r) => r.data.results.slice(0, 5)) })
  const members = useQuery({ queryKey: ['gs-members', term], enabled: enabled && isLibrarian, queryFn: () => api.get('/staff/members/', { params: { q: term } }).then((r) => r.data.results.slice(0, 5)) })

  useEffect(() => {
    const key = (e) => { if (e.key === '/' && !/INPUT|TEXTAREA|SELECT/.test(document.activeElement?.tagName)) { e.preventDefault(); input.current?.focus() } }
    const click = (e) => { if (!box.current?.contains(e.target)) setOpen(false) }
    document.addEventListener('keydown', key); document.addEventListener('mousedown', click)
    return () => { document.removeEventListener('keydown', key); document.removeEventListener('mousedown', click) }
  }, [])

  const go = (path) => { setOpen(false); setQ(''); nav(path) }
  const none = enabled && !books.isFetching && !members.isFetching && !books.data?.length && !members.data?.length

  return (
    <div className="gsearch" ref={box}>
      <input ref={input} value={q} placeholder={isLibrarian ? 'Search books and members' : 'Search books'} aria-label="Search"
        onChange={(e) => { setQ(e.target.value); setOpen(true) }} onFocus={() => setOpen(true)}
        onKeyDown={(e) => { if (e.key === 'Escape') { setOpen(false); e.target.blur() } }} />
      <kbd aria-hidden="true">/</kbd>
      {open && enabled && (
        <div className="gresults">
          {books.data?.length > 0 && <><span className="mono">Books</span>{books.data.map((b) => (
            <button key={`b${b.id}`} onClick={() => go(`/app/catalogue?book=${b.id}`)}><span>{b.title}</span><span className="mono" style={{ padding: 0 }}>{b.authors[0]}</span></button>))}</>}
          {members.data?.length > 0 && <><span className="mono">Members</span>{members.data.map((m) => (
            <button key={`m${m.id}`} onClick={() => go(`/app/members?member=${m.id}`)}><span>{m.name}</span><span className="mono" style={{ padding: 0 }}>{m.email}</span></button>))}</>}
          {none && <div className="none">Nothing matches “{term}”.</div>}
        </div>)}
    </div>
  )
}
