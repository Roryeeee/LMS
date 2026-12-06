# Frontend: theme, aesthetic and structure

The source of truth for how the site should look, move and feel. Any new page or component must follow it.
For APIs and data, see [BACKEND.md](BACKEND.md).

**Reference:** `design-ref/635a4e6c4a59646b6adb4832f5e27ca3.png`, a Dribbble concept for an art-award site. We borrow its **visual grammar and motion only**. Its name ("talanton"), artwork and copy are never used. The library's own name is **Ichangu Narayan Library** (wordmark in `src/components/Layout.jsx`, `SiteMenu.jsx`, `AppShell.jsx`, `AuthLayout.jsx`).

## Mood
Quiet, editorial and archival, like a well-kept catalogue or a museum ledger. Generous whitespace, fine hairlines, large calm serif headlines, small precise mono labels. Premium through restraint: one accent colour, no shadows on UI chrome, no gradients except on the silver token, nothing loud.

## Two shells, one aesthetic
The same tokens, fonts, hairlines and details are used everywhere, but the **structure** differs.

| | Public shell (`components/Layout.jsx`) | App shell (`app/AppShell.jsx`) |
|---|---|---|
| Where | `/` and `/books/:id` | everything under `/app/*` |
| Feel | Editorial: hero, large serif headlines, floating stamps and coin, bands, meander, FAQ | **A management system:** sidebar, top bar, dashboard, data tables, drawers and modals |
| Structure | Header, sections, footer | 248px sidebar (nav groups, user card), 60px top bar (breadcrumbs, global search, theme), dense content area |
| Headlines | Huge serif (up to 6.8rem) | Serif at about 2rem, in a page header with actions |
| Lists | Ledger rows | `DataTable` (sortable mono headers, hairline rows, pagination) |
| Detail views | Separate page | **Drawer** from the right (Esc closes, focus is trapped and restored) |
| Forms | Underline fields on a rust band | Same underline fields inside panels, drawers and modals |
| Motion | Dramatic: word reveals, parallax, tilt | Restrained: a short page fade, KPI count-up, drawer and modal slide |

**Rule:** hero sections, stamps, the meander and giant headlines belong to the public shell and the auth screens only. Never use them inside `/app`.

**Auth screens** (`/login`, `/register`, `/forgot`, `/reset`, `/first-password`) use `pages/auth/AuthLayout.jsx`: a charcoal story panel with the silver token beside an underline form. They are our own screens: Keycloak is never shown.

## Palette (`src/styles/tokens.css`)
| Token | Light | Dark theme | Use |
|---|---|---|---|
| `--bg` | `#ebeae5` | `#141414` | warm grey paper |
| `--surface` | `#f3f2ee` | `#1c1c1b` | cards, picker background |
| `--ink` | `#161616` | `#ebeae5` | headings, primary buttons |
| `--ink-2` | `#4a4946` | `#b4b2ab` | body copy |
| `--muted` | `#8a8984` | `#85837d` | labels, placeholders |
| `--rule` | `#cfcdc6` | `#2f2f2d` | hairlines |
| `--accent` | `#2f2fc4` indigo | `#9a9aff` | eyebrow dots, dates and meta, active nav dot, ledger top rule, focus ring |
| `--ok` / `--warn` / `--bad` | muted green / ochre / brick | lighter versions | status only |

- **Full-width bands** re-scope the palette, so every component inside adapts automatically:
  - **`.band--dark`** is charcoal `#222`, used for feature sections built around the silver token.
  - **`.band--rust`** is `#5a2c17`, used for form sections (Desk, Staff accounts, copy management).
- **Dark theme:** follows the OS. The header's **Theme** button overrides it and is stored in `localStorage` (`src/theme.js`). In dark mode, bands stay dark or rust.
- **Never** add a second accent colour or use the accent for large fills.

## Typography
| Role | Font | Rules |
|---|---|---|
| Display | **Newsreader** (variable, `@fontsource-variable/newsreader`) | Weight 400 only. Tight tracking (-0.02 to -0.035em). Hero `h1` is `clamp(3.2rem, 8vw, 6.8rem)`. Headlines end with a full stop: "The Stacks.", "On loan.", "Past due." |
| Body | **Inter** (variable) | 15px, line height 1.6, colour `--ink-2`, at most about 60 characters wide |
| Labels | **IBM Plex Mono** 400 | 10.5 to 11px, UPPERCASE, 0.12 to 0.14em tracking. Used for eyebrows, field labels, stats labels, dates, statuses, counters, footer |

Fonts are self-hosted through Fontsource and imported in `src/main.jsx`. There are no CDN fonts.

## Voice
Short, calm, slightly literary sentences. Headline formula: two to four words and a full stop ("Every loan is numbered.", "Back on the shelf.", "A new librarian."). Buttons are verb phrases: "Issue the loan", "Log the return", "Add the title". Dates use the `dd.mm.yyyy` format (`date()` in `src/format.js`). Money uses `money()`.

## Signature patterns (all in `src/components/`)
| Pattern | Component | Notes |
|---|---|---|
| Eyebrow | `Eyebrow` in `ui.jsx` | 6px accent dot plus mono label, above every section heading |
| Section header | `SectionHead` | Eyebrow plus serif `h2`, with an optional short aside on the right |
| Stats row | `Stats` | 3 to 5 columns, mono label over serif value, hairline above. Numbers count up. |
| Ledger | `Ledger` + `LedgerRow` | **The default way to show any list.** Indigo top rule. Roman numeral · serif title (+ sub) · body · accent mono meta (or `actions`). A hairline draws in on hover for linked rows. |
| Meander band | `Meander` | Greek-key strip between full-width bands |
| Silver token | `Token.jsx` | SVG coin: ring text, dotted rim, big serif numeral. The hero centrepiece, wrapped in `Tilt`. |
| Token card | `TokenCard.jsx` | Result of an action (loan issued, return logged, account created): coin, number, one-sentence message, mono footer. `error` variant has a brick border. |
| Stamp | `Stamp.jsx` | Perforated "ex libris" card for a book. Top colour band comes from the genre (`genreColor.js`). Floats in heroes. |
| Forms | `Field`, `Chips`, `Check`, `FieldCount` | Underline-only inputs, mono labels, italic serif placeholders. The underline draws in on focus. Pill chips for single choice. Square checkboxes. A live "n / N fields" counter next to the submit button. |
| Spec list | `SpecList` | Mono label ⟷ value rows, used beside forms to state the rules |
| Accordion | `Accordion` | Serif questions, `+` rotating to `×`, hairlines |
| Status | `StatusBadge` | Coloured dot plus mono uppercase label. Never a filled pill. |
| Button | `Button` | Small (38px), 2px radius, ink fill, with a square arrow tile that nudges right on hover. Variants: `ghost` (outline), `quiet` (text), `arrow={false}`. |

## Full-screen menu (`components/SiteMenu.jsx`)
The public header holds only the wordmark, one call to action and a pill **Menu** button at every width. It opens a full-screen overlay in the dark palette: large numbered serif links (rise in with a stagger), the silver token with live stats, theme toggle and log out. Esc closes, focus is trapped (`src/useDialog.js`, shared with app drawers and modals), scroll is locked. Hash links (`/#borrowing`, `/#questions`, `/#search`) scroll after navigation, handled in `Layout`.

## Reservations in the UI
- `ReserveButton` (public book page and app catalogue drawer) requests a hold, or shows the member's current request state.
- Member: `/app/reservations` (Active / Past, cancel or release) plus a "Ready to collect" KPI and panel on the overview.
- Librarian: `/app/requests` queue (approve with a copy picker, reject with a note, release a hold) with a pending badge in the sidebar; "Held for pickup" panel on the Desk; a Requests KPI on the dashboard.
- Copy status selects no longer offer Reserved (`settable()` in `Books.jsx`); it is set only by approving a request.
- `StatusBadge` gained pending, approved ("Ready to collect"), collected, rejected, cancelled and expired.

## Public page anatomy
1. **Hero** (`.hero`): eyebrow, a big `h1` using `SplitText`, a lede, actions. Optionally `.hero-art` with a floating Token and Stamps, then `Stats`.
2. **Bands** (`.band`): each section is a full-width band with `.wrap` (max 1180px). Use `.split` (5/7 columns) for heading-left / content-right layouts.
3. Alternate light and dark/rust bands, with a `Meander` between them.
4. The footer is shared: four mono-labelled columns, a boxed roman badge, and "Back to top ↑".

Current public pages: the catalogue home (`/`) and the book detail page (`/books/:id`). Everything else lives in the app shell under `/app/*`.

## Renewals and payments in the UI
- **My loans:** an active loan shows a quiet **Renew** button while it has renewals left and is not overdue. A refusal from the API is shown as a toast.
- **Fines (member):** a Payments panel lists payments and waived fines (`useMyPayments`).
- **Members drawer (librarian):** "Waive a fine" (amount plus required reason) and a Payments history table.

## App building blocks (`src/app/components/index.jsx`)
| Block | Use |
|---|---|
| `PageHeader` | Title, one-line description, actions |
| `Kpis` | One bordered strip of hairline-divided cells, with mono label, serif value (counts up) and a note. Tones: `alert`, `accent`. |
| `Panel` | Bordered box with a mono header. `rust` is for the circulation panel only. `flush` removes padding for tables. |
| `Toolbar`, `SearchInput`, `Select` | Table filters above a `DataTable` |
| `DataTable` + `Pager` | Column config, optional `sort`, row click, loading skeleton, empty and error states, DRF pagination |
| `Drawer`, `Modal`, `ConfirmDialog` | Detail panels and dialogs, with focus trap and Esc |
| `Tabs`, `KV`, `Subhead` | Inside drawers |

Nav per role lives in `app/nav.js` (librarian: Dashboard, Catalogue, Desk, Requests, Overdue, Books, Inventory, Members, Branches, Staff, Account; member: Overview, Catalogue, My loans, Reservations, Fines, Account). Drawers are deep-linkable with `?book=<id>` and `?member=<id>`.

## Motion (`src/motion/index.jsx`, using the `motion` package)
| Effect | Helper | Spec |
|---|---|---|
| Page transition | in `Layout` (`AnimatePresence` + `useOutlet`) | 8px rise and fade, 0.45s |
| Headline | `SplitText` | Words rise out of a mask with a 60ms stagger. Real text stays for screen readers. |
| Scroll reveal | `Reveal`, `Stagger` + `staggerChild` | 16px rise and fade, once, list stagger 50ms |
| Numbers | `CountUp` | 1.2s count-up on first view. Pass `format` for money or years. |
| Coin | `Tilt` | Spring tilt toward the pointer, up to 14° |
| Stamps | `Float` | Idle float of about 10px over 6 to 8s, plus scroll parallax |
| Nav | `layoutId="nav-dot"` | Active dot slides between links |
| Micro | CSS | Underline draw on focus or hover, button arrow nudge |

- **Easing:** always `EASE = [0.22, 1, 0.36, 1]` (CSS `--ease`).
- **Properties:** animate only `transform` and `opacity`.
- **Reduced motion:** `<MotionConfig reducedMotion="user">` in `main.jsx` plus a CSS media query in `base.css`. With reduced motion, everything appears instantly. Never remove either.

## Accessibility
- The focus ring is a 1.5px accent outline and is always visible.
- There is a skip link and labelled form fields, and `aria-live` on counters and toasts.
- Text must meet AA contrast on paper, charcoal and rust.
- Layouts collapse to one column below 880px. Below 720px the nav becomes a "Menu" panel and ledger rows stack.

## Files
```
frontend/src/
├── main.jsx              fonts, CSS layers, MotionConfig, QueryClient, AuthProvider
├── App.jsx               routes: public shell, auth screens, /app (RequireAuth + RequireRole), old-path redirects
├── auth/                 AuthProvider (useAuth), session.js (in-memory token, single-flight refresh), api.js (axios + bearer + retry), errors.js
├── hooks.js              useStats, useRules, useMe, useMyLoans
├── format.js             money, date, datetime, pad, roman, daysBetween, dueLabel
├── theme.js              light/dark toggle
├── motion/index.jsx      Reveal, Stagger, SplitText, CountUp, Tilt, Float, EASE
├── styles/               tokens → base → layout → components → auth → app (plain CSS, no framework)
├── components/           public shell + shared primitives: Layout, ui.jsx, Token, TokenCard, Stamp, StatusBadge, CopyDots, MemberPicker, Toast, ...
├── pages/                Catalog (landing), BookDetail, auth/ (Login, Register, Forgot, Reset, FirstPassword, AuthLayout, PasswordInput)
└── app/                  AppShell, nav.js, GlobalSearch, components/ (app primitives),
                          pages/ (Home, Catalogue, Loans, Fines, Desk, Books, Inventory, Members, Overdue, Branches, Staff, Account)
```

## Rules for new work
- Build from the primitives in `components/ui.jsx`. Don't add one-off styles when a pattern already exists.
- **Public pages:** lists are ledgers, results are token cards, forms go on a rust band with a spec list beside them.
- **App pages:** lists are `DataTable`s, details open in a `Drawer`, create and edit use a `Modal` or the drawer, and results of an action are `TokenCard`s.
- Use the palette tokens only, never raw hex values in components.
- Keep the data layer (`auth/`, `hooks.js`, TanStack Query keys) separate from presentation.
- Call the API through `api` from `src/auth` (paths relative to `/api`, with trailing slashes). Never import `axios` directly in a page.

## Dev notes
- `vite.config.js` also proxies `/api` to the backend, so the refresh cookie is same-origin.
- The dev server runs in the `frontend` container. After changing `package.json`, run `docker compose exec frontend npm install && docker compose restart frontend`.
- `vite.config.js` uses `watch.usePolling`, because file-change events don't cross the Windows → Docker bind mount.
