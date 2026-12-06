import { useQuery } from '@tanstack/react-query'
import { api, useAuth } from './auth'

export const useStats = () => useQuery({ queryKey: ['stats'], queryFn: () => api.get('/catalog/stats/').then((r) => r.data), staleTime: 60_000 })
export const useMe = () => { const { user } = useAuth(); return useQuery({ queryKey: ['me', user?.id], queryFn: () => api.get('/me/').then((r) => r.data), enabled: !!user }) }
export const useMyLoans = () => { const { user } = useAuth(); return useQuery({ queryKey: ['myloans', user?.id], queryFn: () => api.get('/me/loans/').then((r) => r.data), enabled: !!user }) }

/** Lending rules with sensible fallbacks while stats load. */
export function useRules() {
  const s = useStats().data
  return {
    loanDays: s?.loan_period_days ?? 14,
    perDay: s?.fine_per_day ?? '0.50',
    cap: s?.max_fine_per_loan ?? '25.00',
    block: s?.max_fine_before_block ?? '10.00',
  }
}

/** The signed-in member's reservations. status: 'active' | 'history' | undefined (all). */
export function useMyReservations(status) {
  const { user } = useAuth()
  return useQuery({
    queryKey: ['myreservations', user?.id, status ?? 'all'],
    queryFn: () => api.get('/me/reservations/', { params: status ? { status } : {} }).then((r) => r.data),
    enabled: !!user,
  })
}

/** The signed-in member's payments and waived fines, newest first. */
export const useMyPayments = () => { const { user } = useAuth(); return useQuery({ queryKey: ['mypayments', user?.id], queryFn: () => api.get('/me/payments/').then((r) => r.data), enabled: !!user }) }
