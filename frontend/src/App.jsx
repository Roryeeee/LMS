import { lazy, Suspense } from 'react'
import { Navigate, Route, Routes, useLocation } from 'react-router-dom'
import { useAuth } from './auth'
import Layout from './components/Layout'
import Catalog from './pages/Catalog'
import BookDetail from './pages/BookDetail'
const Login = lazy(() => import('./pages/auth/Login'))
const Register = lazy(() => import('./pages/auth/Register'))
const Forgot = lazy(() => import('./pages/auth/Forgot'))
const Reset = lazy(() => import('./pages/auth/Reset'))
const FirstPassword = lazy(() => import('./pages/auth/FirstPassword'))
const AppShell = lazy(() => import('./app/AppShell'))
const Home = lazy(() => import('./app/pages/Home'))
const Catalogue = lazy(() => import('./app/pages/Catalogue'))
const Loans = lazy(() => import('./app/pages/Loans'))
const Fines = lazy(() => import('./app/pages/Fines'))
const Desk = lazy(() => import('./app/pages/Desk'))
const Books = lazy(() => import('./app/pages/Books'))
const Inventory = lazy(() => import('./app/pages/Inventory'))
const Members = lazy(() => import('./app/pages/Members'))
const Overdue = lazy(() => import('./app/pages/Overdue'))
const Branches = lazy(() => import('./app/pages/Branches'))
const Staff = lazy(() => import('./app/pages/Staff'))
const Account = lazy(() => import('./app/pages/Account'))
const Reservations = lazy(() => import('./app/pages/Reservations'))
const Requests = lazy(() => import('./app/pages/Requests'))

function RequireAuth({ children }) {
  const { isAuthed } = useAuth()
  const loc = useLocation()
  return isAuthed ? children : <Navigate to={`/login?next=${encodeURIComponent(loc.pathname + loc.search)}`} replace />
}

function RequireRole({ role, children }) {
  const { hasRole } = useAuth()
  return hasRole(role) ? children : <Navigate to="/app" replace />
}

const staff = (el) => <RequireRole role="librarian">{el}</RequireRole>
const member = (el) => <RequireRole role="member">{el}</RequireRole>
const to = (path) => <Navigate to={path} replace />

export default function App() {
  return (
    <Suspense fallback={<div className="splash" role="status" aria-label="Loading"><span className="wordmark">Ichangu Narayan Library</span></div>}>
    <Routes>
      {/* Public, editorial shell */}
      <Route element={<Layout />}>
        <Route path="/" element={<Catalog />} />
        <Route path="/books/:id" element={<BookDetail />} />
      </Route>

      {/* Our own sign-in screens (Keycloak stays behind the API) */}
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />
      <Route path="/forgot" element={<Forgot />} />
      <Route path="/reset" element={<Reset />} />
      <Route path="/first-password" element={<FirstPassword />} />

      {/* The management app */}
      <Route path="/app" element={<RequireAuth><AppShell /></RequireAuth>}>
        <Route index element={<Home />} />
        <Route path="catalogue" element={<Catalogue />} />
        <Route path="loans" element={member(<Loans />)} />
        <Route path="reservations" element={member(<Reservations />)} />
        <Route path="fines" element={member(<Fines />)} />
        <Route path="desk" element={staff(<Desk />)} />
        <Route path="requests" element={staff(<Requests />)} />
        <Route path="overdue" element={staff(<Overdue />)} />
        <Route path="books" element={staff(<Books />)} />
        <Route path="inventory" element={staff(<Inventory />)} />
        <Route path="members" element={staff(<Members />)} />
        <Route path="branches" element={staff(<Branches />)} />
        <Route path="staff" element={staff(<Staff />)} />
        <Route path="account" element={<Account />} />
        <Route path="*" element={to('/app')} />
      </Route>

      {/* Old addresses */}
      <Route path="/loans" element={to('/app/loans')} />
      <Route path="/fines" element={to('/app/fines')} />
      <Route path="/staff/desk" element={to('/app/desk')} />
      <Route path="/staff/books" element={to('/app/books')} />
      <Route path="/staff/overdue" element={to('/app/overdue')} />
      <Route path="/staff/accounts" element={to('/app/staff')} />
      <Route path="*" element={to('/')} />
    </Routes>
    </Suspense>
  )
}
