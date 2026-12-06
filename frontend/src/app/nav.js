const account = { to: '/app/account', label: 'Account' }

export const NAV = {
  librarian: [
    { group: 'Library', items: [{ to: '/app', label: 'Dashboard', end: true }, { to: '/app/catalogue', label: 'Catalogue' }] },
    { group: 'Circulation', items: [{ to: '/app/desk', label: 'Desk' }, { to: '/app/requests', label: 'Requests', badge: 'requests' }, { to: '/app/overdue', label: 'Overdue', badge: 'overdue' }] },
    { group: 'Administration', items: [
      { to: '/app/books', label: 'Books' }, { to: '/app/inventory', label: 'Inventory' }, { to: '/app/members', label: 'Members' },
      { to: '/app/branches', label: 'Branches' }, { to: '/app/staff', label: 'Staff' }] },
    { group: 'You', items: [account] },
  ],
  member: [
    { group: 'Library', items: [{ to: '/app', label: 'Overview', end: true }, { to: '/app/catalogue', label: 'Catalogue' }] },
    { group: 'My library', items: [{ to: '/app/loans', label: 'My loans' }, { to: '/app/reservations', label: 'Reservations' }, { to: '/app/fines', label: 'Fines' }] },
    { group: 'You', items: [account] },
  ],
}

/** [group, label] for the breadcrumb of the current path. */
export function crumbsFor(groups, pathname) {
  let best = null
  for (const g of groups) for (const it of g.items) {
    const hit = it.end ? pathname === it.to : pathname === it.to || pathname.startsWith(`${it.to}/`)
    if (hit && (!best || it.to.length > best.it.to.length)) best = { g, it }
  }
  return best ? [best.g.group, best.it.label] : ['Library']
}
