# Backend: context and history

> **This copy targets Vercel.** Keycloak, Celery, Redis and the worker/beat containers were removed.
> Where the sections further down still mention them, the section below wins. The original Docker +
> Keycloak + Celery version is kept in the sibling folder `LMS-docker-keycloak`.

## Vercel edition (current)

| Was | Now |
|---|---|
| Keycloak (OIDC) | Django users + our own tokens: a 15-minute HS256 access JWT (signed with `JWT_SIGNING_KEY`, defaults to `DJANGO_SECRET_KEY`) and a rotating opaque refresh token (httpOnly `lms_refresh` cookie, stored hashed in `accounts.RefreshToken`, 14 days). Reusing an old refresh token revokes the user's whole session family. The `/api/auth/*` request and response shapes are unchanged, so the frontend did not change. |
| Roles from the token | `Profile.role` in the database, so a role change applies immediately. |
| Temporary staff password | `Profile.must_change_password` (login answers 409 `password_change_required` until `first-password`). |
| Celery worker | Emails send inline, after the DB commit, through `notifications.email.notify`. A mail failure is logged and never undoes the action. |
| Celery Beat | One Vercel Cron Job (`vercel.json` → `GET /api/cron/nightly`, daily 00:00 UTC, needs `Authorization: Bearer $CRON_SECRET`). It runs overdue fines, expiring holds and due reminders. |
| Redis | `DatabaseCache` (table `lms_cache`, created by a migration). Setting `REDIS_URL` switches back to Redis. Popular searches live in `catalog.SearchTerm`. |
| Local Postgres | `DATABASE_URL` (Neon). Falls back to the `POSTGRES_*` variables. |

### Email (Gmail)
Templates are in `backend/notifications/templates/emails/` (`<name>.html` + `<name>.txt`, all extending `base.html`); subjects are in `notifications/email.py`, the senders in `notifications/tasks.py`.
Welcome, staff credentials, password reset, password changed, loan receipt, return receipt, renewal, due reminder, overdue, reservation ready / rejected / expired, payment or waiver receipt, and account suspended / reinstated.

1. In the library's Google account turn on 2-Step Verification, then create an **App Password** (Account → Security → App passwords).
2. Set `EMAIL_HOST_USER` (the Gmail address), `EMAIL_HOST_PASSWORD` (the 16-character app password) and `DEFAULT_FROM_EMAIL` (`Ichangu Narayan Library <address>`). Host, port and TLS default to `smtp.gmail.com`, 587, on.
3. Gmail allows roughly 500 messages a day on a normal account, and rewrites the From address to the account's own.
4. Check it with `python manage.py sendtestemail someone@example.org`.

### Deploying
Vercel environment variables: `DJANGO_DEBUG=0`, `DJANGO_SECRET_KEY`, `DATABASE_URL`, `DJANGO_ALLOWED_HOSTS`, `FRONTEND_URL`, `CORS_ALLOWED_ORIGINS`, `CRON_SECRET`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `DEFAULT_FROM_EMAIL` (and optionally `JWT_SIGNING_KEY`, `SUPPORT_EMAIL`, `LIBRARY_NAME`).
Once, from your machine with `DATABASE_URL` exported: `python manage.py migrate` then `python manage.py create_librarian --email you@example.org --first You` (prompts for the password).
Limits to know about: Vercel Cron on the Hobby plan runs once a day, and a function has a time limit, so a very large nightly batch should move to a paid plan or be split.

The Library Management System's backend: what it is, how it fits together, what has been done, and what to watch out for.
For the look and feel of the site, see [FRONTEND.md](FRONTEND.md).

## Stack
| Piece | Choice |
|---|---|
| API | Django 5 + Django REST Framework (`backend/`) |
| Database | PostgreSQL 16 |
| Cache, broker | Redis 7 (django-redis cache, Celery broker and result backend) |
| Background jobs | Celery worker + Celery Beat |
| Auth | Keycloak 26 (OIDC). The backend only verifies tokens and never stores passwords. |
| Email (dev) | Mailpit: SMTP on `:1025`, inbox at http://localhost:8025 |
| Runtime | `docker-compose.yml` runs `postgres`, `redis`, `mailpit`, `keycloak`, `backend`, `worker`, `beat`, `frontend` |

Config lives in `.env` (copied from `.env.example`) and is read in `backend/config/settings.py`.

## Apps and files
```
backend/
├── config/        settings.py (all settings + Celery Beat schedule), celery.py, urls.py
├── accounts/      Profile model, Keycloak JWT auth, role permissions, Keycloak admin client, staff/member API
├── catalog/       Branch, Genre, Author, Book, BookCopy; full-text search + Redis cache; stats; staff CRUD
├── circulation/   BorrowRecord; checkout/return services (row locking); fines; Celery jobs
├── notifications/ Celery email tasks (welcome, staff credentials, due reminder)
└── tests/         pytest-django suite
keycloak/realm-lms.json   realm imported by Keycloak on start
```

## Data model
- **Profile** (`accounts`): OneToOne to the Django `User`.
  - `keycloak_id` (unique, the token's `sub`) and `role` (`librarian` or `member`)
  - `phone`, `max_active_loans` (default 5), `outstanding_fines`, `is_suspended`
- **Branch**, **Genre**, **Author**: name-only lookup tables. Branch and Genre names are unique.
- **Book**: the general information.
  - `title`, `isbn` (unique), `authors` and `genres` (M2M), `description`, `published_year`
  - `search_vector` (GIN index), maintained by signals in `catalog/signals.py`
- **BookCopy**: one physical item, with `book`, `barcode` (unique), `branch`, `condition_notes` and `status`. The status is one of `available`, `borrowed`, `reserved`, `in_maintenance`, `lost`.
- **BorrowRecord** (`circulation`): one loan.
  - `copy`, `member`, `issued_by` (the staff Profile)
  - `borrowed_at`, `due_date`, `returned_at`, `fine_amount`
  - `status` (`active` / `overdue` / `returned`) and `reminder_sent_at`
  - **Constraint `one_open_loan_per_copy`:** a partial unique index on `copy` where `returned_at IS NULL`. The database itself refuses a second open loan on the same copy.

- **PasswordResetToken** (`accounts`): `keycloak_id`, `email`, `token_hash` (unique), `expires_at`, `used_at`.
- **Payment** (`accounts`): `member`, `amount`, `received_by`, `created_at`. A record of fines paid at a desk.

Migrations: `0001_initial` in each app, plus `accounts/0002` and `0003` (payment kind/reason) and `circulation/0002` (reservations), `0003` (renewals) and `0004` (overdue notice). `makemigrations --check` reports no drift.

## Auth and roles (Keycloak behind our own screens)
Keycloak is the identity store (accounts, password checks, roles). **The browser never visits Keycloak.** Login, sign-up, forgot and change password are screens on our site, and the backend talks to Keycloak for them (`accounts/auth_views.py`, `accounts/keycloak_admin.py`).

- **Realm `lms`** (`keycloak/realm-lms.json`):
  - Realm roles are `member` (the default) and `librarian`. Keycloak's own registration is **off**: accounts are created only through `/api/auth/register/` or by staff.
  - **`lms-backend` client:** confidential (secret `lms-backend-secret`), direct access grants **on** (used for the password grant), an audience mapper that puts `lms-backend` in `aud`, and a service account holding `realm-management: manage-users, view-users, view-realm`.
  - **`lms-frontend` client:** no longer used by the app (kept in the realm export, harmless).
  - **Seeded librarian:** `admin.librarian@lms.local` / `librarian`.
  - The realm file is imported only when Keycloak starts with an empty database. After changing it, run `docker compose up -d --force-recreate keycloak`. **That recreates the realm, so accounts created earlier are lost.**
- **Tokens:**
  - The **access token** (about 5 minutes) is returned in JSON, and the frontend keeps it **in memory only**.
  - The **refresh token** is an **httpOnly cookie** `lms_refresh` (`SameSite=Strict`, `Path=/api/auth/`, `Secure` when not in DEBUG). JavaScript can't read it.
  - The Vite dev server proxies `/api` to Django, so the cookie is same-origin and no CORS is involved.
- **`accounts/authentication.py`:** verifies RS256 bearer tokens against the realm JWKS and checks `aud = lms-backend`. The issuer check is disabled (the Keycloak hostname differs between container and host). On a user's first request it creates the User and Profile and queues the welcome email.
- **`accounts/permissions.py`:** `IsLibrarian` and `IsMember` read `realm_access.roles` from the token. Everything under `/api/staff/` is librarian-only.
- **Auth endpoints** (`/api/auth/`, anonymous, rate limited to 20 per minute per IP through the Redis cache):

| Endpoint | Behaviour |
|---|---|
| `POST login` | Password grant. Wrong credentials give a generic **401**. A staff account still on its temporary password gives **409** `password_change_required`, but only when the password was correct. |
| `POST first-password` | Confirms the emailed temporary password, sets the user's own and clears the required action, then logs in. |
| `POST refresh` | Rotates the cookie and returns a new access token. **401** if missing or expired. |
| `POST logout` | Revokes the refresh token and clears the cookie. |
| `POST register` | Creates a Keycloak user with the member role (permanent password, 8+ characters), creates the Profile, queues the welcome email, then logs in. **409** if the email exists. |
| `POST forgot` | **Always 200**, so nobody can tell which emails have accounts. If the account exists, stores a `PasswordResetToken` (sha256 of the token only, valid 60 minutes) and queues the reset email with a `{FRONTEND_URL}/reset?token=…` link. |
| `POST reset` | Valid once. Sets the password, marks the token used, and ends the user's sessions. |
| `POST change-password` | Signed in. Requires the current password. |

- **Staff accounts:** `POST /api/staff/accounts/` generates a temporary password, creates the Keycloak user (`temporary: true`, `UPDATE_PASSWORD` action, `librarian` role), creates the Profile and queues `send_staff_credentials_email`. The new librarian signs in with it, lands on `/first-password`, and picks their own.
- **Trade-off accepted:** because the browser never reaches Keycloak, Keycloak's browser single sign-on across other apps and its MFA screens are not used.

## API
| Method and path | Who | What |
|---|---|---|
| `GET /api/catalog/books/?q=&genre=&author=&branch=&page=` | public | Full-text search (Redis-cached). Each result includes `available_copies` and `total_copies`. |
| `GET /api/catalog/books/<id>/` | public | Book detail |
| `GET /api/catalog/books/<id>/copies/` | public | Copies with branch name and status (not paginated) |
| `GET /api/catalog/popular-searches/` | public | Top searches from a Redis sorted set |
| `GET /api/catalog/stats/` | public | Counts (titles, copies, available, branches, genres) and lending rules |
| `GET /api/catalog/branches/`, `/genres/` | public | Lookup lists |
| `GET /api/me/` | signed in | Own profile, including `outstanding_fines` and `roles` |
| `GET /api/me/loans/` | signed in | Own loans, newest first |
| `POST /api/me/loans/<id>/renew/` | signed in | Renew own loan |
| `GET /api/me/payments/` | signed in | Own payments and waivers |
| `POST /api/staff/loans/<id>/renew/` | librarian | Renew any loan |
| `POST /api/staff/members/<id>/waivers/` `{amount, reason}` | librarian | Waive part or all of a member's fines |
| `GET /api/staff/members/<id>/payments/history/` | librarian | A member's payments and waivers |
| `POST /api/staff/checkout/` `{barcode, member_id}` | librarian | Issue a loan. **409** if the copy is unavailable, **403** if the member isn't eligible, **400** if unknown. |
| `POST /api/staff/return/` `{barcode, damaged}` | librarian | Return a copy. Calculates the fine. `damaged` sends the copy to `in_maintenance`. |
| `GET /api/staff/overdue/` | librarian | Open overdue loans |
| `GET/POST /api/staff/accounts/` | librarian | List or create librarians |
| `GET /api/staff/members/?q=&suspended=&page=` | librarian | Paginated member table with `active_loans` |
| `GET/PATCH /api/staff/members/<id>/` | librarian | Member detail. Only `is_suspended`, `max_active_loans` and `phone` can be edited. |
| `GET /api/staff/members/<id>/loans/` | librarian | A member's loans |
| `POST /api/staff/members/<id>/payments/` `{amount}` | librarian | Record a fine payment. Clamped so the balance never goes below 0, and logged as a `Payment`. |
| `GET /api/staff/dashboard/` | librarian | Loans/returns today, active, overdue, copies, members, fines owed, and the 12 latest loan events |
| `/api/staff/branches/` (ViewSet) | librarian | Branch CRUD with `copy_count`. Deleting a branch that holds copies gives **409**. |
| `/api/staff/books/` (ViewSet) | librarian | Book CRUD. `authors` and `genres` are lists of names, created if new (`NameListField`). |
| `/api/staff/copies/` (ViewSet) | librarian | Copy CRUD, paginated, filterable by `status`, `branch`, `book`, `barcode`, and searchable with `?q=` (barcode or title) |
| `/admin/` | Django superuser | Django admin (optional now that branches have their own page) |

## Borrowing rules (`circulation/services.py`)
- **`checkout`:** runs in `transaction.atomic()`.
  1. `select_for_update()` locks the **copy** row, then the **member** row.
  2. Eligibility: the member isn't suspended, `outstanding_fines < MAX_FINE_BEFORE_BLOCK`, they have fewer open loans than `max_active_loans`, and none of their loans is overdue.
  3. The copy must be `available`.
  4. Creates the BorrowRecord (due in `LOAN_PERIOD_DAYS`) and sets the copy to `borrowed`.
  5. An `IntegrityError` from the partial unique index also becomes `CopyUnavailable`.
- **`return_copy`:** locks the copy and its open loan, sets `returned_at`, finalises the fine and adds only the change to `Profile.outstanding_fines` with an `F()` expression. The copy goes back to `available`, or to `in_maintenance` if damaged.
- **Fine:** `min(days_late × FINE_PER_DAY, MAX_FINE_PER_LOAN)`.
- Each checkout or return bumps the catalogue cache version.

Settings from `.env`: `MAX_RENEWALS=2`, `RENEWAL_DAYS=14`, `LOAN_PERIOD_DAYS=14`, `FINE_PER_DAY=0.50`, `MAX_FINE_PER_LOAN=25.00`, `MAX_FINE_BEFORE_BLOCK=10.00`.

## Reservations (`circulation/reservations.py`)
A member requests a book (any book, even with no copy on the shelf). A librarian approves it, which locks one available copy, sets it `reserved` and holds it for that member for `RESERVATION_HOLD_DAYS` (3). Settings: `RESERVATION_HOLD_DAYS`, `MAX_ACTIVE_RESERVATIONS` (3).
- **Model `Reservation`:** status `pending → approved → collected`, or `rejected` / `cancelled` / `expired`. Partial unique constraints: one active request per member and book; one approved reservation per copy.
- **Request rules:** refused (409/403) if suspended, at the limit, already requested, or the member already has the book on loan.
- **Approve:** needs a free copy (409 `NoCopyAvailable` otherwise); optional `copy` id to choose which. Emails "ready to collect".
- **Checkout:** a held copy can only be issued to its holder (409 "Held for …" for anyone else); doing so marks the reservation `collected` and the loan carries `from_reservation: true`. A `reserved` copy with no hold stays refused.
- **Hand-set status guard:** staff cannot set `reserved` by hand (400) or change a held copy's status (409); release the hold instead.
- **Expiry:** `circulation.tasks.expire_reservations` (Beat 00:05) releases holds past `expires_at`.
- **Endpoints:** `GET/POST /api/me/reservations/` (`?status=active|history`), `POST /api/me/reservations/<id>/cancel/`, `GET /api/staff/reservations/?status=pending|approved|history|all&q=`, `POST /api/staff/reservations/<id>/approve|reject|cancel/`. The dashboard adds `reservations_pending`, `reservations_approvable`, `reservations_ready`.
- Lock order is copy, then reservation, matching checkout, so there are no deadlocks. Tests: `tests/test_reservations.py`.

## Renewals, waitlist and fine waivers
- **Renewal** (`services.renew`): `POST /api/me/loans/<id>/renew/` (own loans) and `POST /api/staff/loans/<id>/renew/`. Extends the due date by `RENEWAL_DAYS` (14), up to `MAX_RENEWALS` (2) times, tracked in `BorrowRecord.renewal_count`. Refused with **409** if the loan is overdue or returned, the limit is reached, or another member has a pending request for the book. **403** if the member is suspended. Renewing clears `reminder_sent_at` so the new due date gets its own reminder. Loan JSON carries `renewal_count` and `renewals_left`.
- **Waitlist:** when a copy is returned undamaged, `return_copy` calls `reservations.approve` for the oldest pending request on that book, so the copy goes on hold and the member gets the "ready to collect" email. A failure here never fails the return.
- **Overdue email:** `mark_overdue_and_assess_fines` sends one "Your book is overdue" email per loan, stamped in `BorrowRecord.overdue_notified_at`.
- **Payments and waivers:** `Payment` now has `kind` (`payment` / `waiver`) and `reason`. `POST /api/staff/members/<id>/waivers/ {amount, reason}` reduces the balance like a payment but needs a reason. `GET /api/me/payments/` and `GET /api/staff/members/<id>/payments/history/` list them.

## Background jobs
| Task | When | What |
|---|---|---|
| `circulation.tasks.send_due_reminders` | daily 08:00 (Beat) | Open loans due within 48h with `reminder_sent_at` empty: queue an email and stamp the time, so each loan gets one reminder |
| `circulation.tasks.mark_overdue_and_assess_fines` | daily 00:00 (Beat) | Open loans past due: status `overdue`, recalculate the fine, add only the change to the balance (safe to run twice). Queues one overdue email per loan. |
| `notifications.tasks.send_welcome_email` | on a member's first API call | Welcome email |
| `notifications.tasks.send_staff_credentials_email` | on staff creation | Username and temporary password |
| `notifications.tasks.send_due_reminder_email` | from the reminder job | Due-soon email |

The email tasks retry automatically with backoff on SMTP or connection errors. Beat runs in UTC (`CELERY_TIMEZONE = TIME_ZONE = "UTC"`).

## Search and caching (`catalog/search.py`)
- Postgres full-text search on `search_vector`: title weight A, author names B, description C, using the `english` config.
- **Result cache:** the key is `catalog:v{version}:{sha1(params)}`, kept for 10 minutes (`SEARCH_CACHE_TTL`). The stats endpoint uses the same versioned key scheme.
- **Invalidation:** saving a Book or BookCopy, changing a book's authors, and every checkout or return increments `catalog:version`.
- **Popular searches:** `ZINCRBY catalog:popular`.

## Tests (`backend/tests/`)
Run them with `docker compose run --rm backend pytest`.
- `test_circulation.py`:
  - checkout and return
  - loan limit, and the fine threshold blocking checkout
  - **two threads checking out the same copy, where exactly one succeeds**
  - the overdue job is safe to run twice
  - the reminder is sent once
- `test_auth.py`: role mapping from claims, anonymous users rejected on staff endpoints, public catalogue, the stats endpoint.
- `test_staff_books.py`: a librarian creates a book with new authors, a member gets 403, member search works.
- `test_auth_flow.py` (Keycloak mocked): login sets an httpOnly cookie and creates the profile, a wrong password is a generic 401, the temporary-password path gives 409 and `first-password` logs in, refresh rotates and logout clears the cookie, register works and rejects duplicates, forgot always returns 200, a reset token works once and expires, change-password needs the current one, and a Keycloak outage gives 502.
- `test_management.py`: dashboard counts and staff-only access, member search and filters, member PATCH can't change role or fines, a suspended member can't borrow, payments never go below zero, branch delete is blocked while it holds copies, inventory search.

## History of fixes
1. **`catalog/signals.py`:** the search vector update used `SearchVector("authors__name")` inside `.update()`, which Django rejects (`Joined field references are not permitted`). It now fetches the author names first and passes them in as a plain value.
2. **`catalog/serializers.py`:** `StaffBookSerializer` raised `TypeError: 'ManyRelatedManager' object is not iterable`. A `ListField` can't serialise a related manager, so `NameListField` now reads names from the manager and writes plain strings.
3. **Added for the UI:** staff book CRUD, member search `?q=`, `total_copies` on search results, and `/api/catalog/stats/`.
4. **Own login screens:** the `/api/auth/` proxy above replaced the Keycloak redirect flow. Also added the members, payments, dashboard, branches and inventory endpoints for the management app.

## Setup checklist
1. `docker compose up -d --force-recreate keycloak` (to load the realm changes), then `docker compose run --rm backend python manage.py migrate`.
2. In the Keycloak admin (http://localhost:8080, `admin` / `admin`), check that **Clients → lms-backend → Service accounts roles** has `manage-users`, `view-users` and `view-realm`. The import sometimes skips these. Without them, staff creation gets 403.
3. Under **Clients → lms-backend → Client scopes → lms-backend-dedicated → Mappers**, check that an Audience mapper adds `lms-backend`. Without it every login fails with an audience error.
4. Sign in as the seeded librarian and add at least one **Branch** under Administration → Branches. You can't add copies without one.
5. To trigger the jobs by hand: `docker compose exec worker celery -A config call circulation.tasks.mark_overdue_and_assess_fines`.

## Production settings and CI
- With `DJANGO_DEBUG=0`, settings refuse to start unless `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS` and `KEYCLOAK_ADMIN_CLIENT_SECRET` are changed from the dev defaults. Secure cookies and the proxy SSL header are turned on. `CORS_ALLOWED_ORIGINS` and the SMTP settings come from env (see `.env.example`).
- Set `KEYCLOAK_ISSUER` to enforce the token issuer check. It stays off when unset because the dev hostnames differ.
- `.github/workflows/ci.yml` runs `makemigrations --check` and `pytest` (Postgres and Redis services), and builds the frontend.
- Still to do for deployment: gunicorn in place of `runserver`, a built frontend behind nginx or Caddy, Keycloak `start` instead of `start-dev`, and backups.

## Known limitations and next ideas
- **Staff creation isn't atomic across systems.** If the DB insert fails after the Keycloak user is created, the Keycloak user is left behind.
- **The temporary password is sent in plain text by email,** as the spec asks. It stops working once the librarian sets their own at first sign-in.
- **The password grant** sends the user's password from our backend to Keycloak. That is the cost of owning the login screen.
- Reservations are first-come, first-served by `requested_at`, but a librarian can still approve out of order.
- Payments are recorded by librarians only, with no online payment.

## Production
- Run: `cp .env.prod.example .env.prod`, fill every value, then `docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build`.
- Images: `backend/Dockerfile.prod` (gunicorn, non-root, static files via WhiteNoise) and `frontend/Dockerfile.prod` (nginx serving `dist/` and proxying `/api`, `/admin`, `/static`, the same shape as the Vite dev proxy).
- TLS is terminated in front of the `web` service (load balancer or Caddy); HSTS and secure cookies are on when `DJANGO_DEBUG=0`.
- Probes: `/api/healthz` (liveness) and `/api/readyz` (database and Redis).
- Logs are JSON on stdout. Set `SENTRY_DSN` to report errors from Django and Celery.
- Keycloak's redirect URIs and web origins in `keycloak/realm-lms.json` are for localhost; update them for your domain before the first start.

### Backups and restore
The `backup` service writes `lms-YYYY-MM-DD.dump` to the `backups` volume every 24 hours and keeps the newest 14. Copy that volume off the host as well.
Restore: `docker compose -f docker-compose.prod.yml exec -T postgres pg_restore -U lms -d lms --clean --if-exists < lms-YYYY-MM-DD.dump`.
Keycloak accounts live in the separate `kcdata` volume. Back it up the same way, or export the realm from the admin console.
