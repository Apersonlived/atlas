# ATLAS

ATLAS is a multi-account personal productivity, focus, and accountability web
application with isolated workspaces. It helps you define goals, organize them
into projects, break the work into tasks, decide what to do next, and review
your progress without punishment or unnecessary complexity.

## Project status

Milestone 1 (Application Foundation), Milestone 2 (Planning, Subtasks,
Commitment Guard), Milestone 3 (Accounts, Idea Inbox, Export), Milestone 4
(Focus Sessions and Reflections), and Milestone 5 (Calendar Export and Free
Notifications) are implemented. Accounts have isolated workspaces, and the app
includes task-linked focus sessions with a floating timer, interruptions,
daily reflections, a deterministic weekly review, the Idea Inbox, JSON/CSV
export, account deletion, rate-limited authentication, ICS calendar export
with a revocable subscription feed, and deterministic free notifications over
ntfy or Telegram. The backend skeleton, user-scoped PostgreSQL schema,
migrations, project/task CRUD, daily plans, momentum, focus sessions,
reflections, calendar feeds, notification settings/logs, and health endpoints
are in place. The React application provides Today with a daily plan editor,
Overview, plan history, Focus, Reflect, Projects, Tasks, the Idea Inbox,
Calendar, Settings, and an Account page with exports and deletion against
those APIs. Inline AI assistance remains Milestone 6.

Live demo: <https://atlas-u2ib.onrender.com>.

The approved scope (v1.3) is a multi-account application with isolated personal
workspaces, daily planning, optional one-level subtasks, focus sessions, data
export, ICS calendar export, free mobile notifications, and inline AI
assistance. The deployment target is a free-tier public portfolio demo.

The approved UX merges Dashboard and Daily Plan into a Today view with a
separate Overview summary, keeps daily-plan history, and uses sage, apricot,
Fraunces, and Inter as defined in `DESIGN.md`.

- `requirements.md` — product requirements (source of truth, v1.3).
- `AGENTS.md` — engineering instructions and conventions.
- `ROADMAP.md` — milestone roadmap and confirmed engineering decisions.
- `DESIGN.md` — UX/UI design specification.

## Planned stack

| Layer | Technology |
|---|---|
| Frontend | React + TypeScript + Vite (pnpm) |
| Backend | Python + FastAPI + Pydantic v2 |
| Database | PostgreSQL + SQLAlchemy 2.0 + Alembic + psycopg 3 |
| Authentication | Session cookies + Argon2id |
| Typography | Fraunces + Inter (self-hosted) |
| Calendar export | ICS |
| Notifications | ntfy or Telegram (free) |
| Infrastructure | Docker Compose for PostgreSQL |
| Deployment | Single-origin Docker service (Render) + Neon PostgreSQL |

FastAPI and the React dev server run locally. Only PostgreSQL runs in Docker
during development. Any public deployment must use HTTPS, a single origin where
possible, and never expose Uvicorn directly to the internet.

## Repository layout

```text
atlas/
  AGENTS.md
  requirements.md
  ROADMAP.md
  DESIGN.md
  README.md
  .env.example
  render.yaml         # Render blueprint (single-origin deployment)
  backend/            # FastAPI app, Alembic migrations, tests
  frontend/           # React + Vite app
  infra/              # Dockerfile for Render, docker-compose.yml for PostgreSQL
  app.py              # legacy ANCHOR Streamlit prototype (reference only)
  database.py         # legacy ANCHOR SQLite layer (reference only)
```

The files `app.py`, `database.py`, `requirement.txt`, and `data/anchor.db` are a
retired Streamlit/SQLite prototype. They are kept for reference only. Do not
extend them.

## Prerequisites

- Python 3.14+ (the local virtual environment uses 3.14.7)
- Node.js 24+ and pnpm 10+
- Docker Desktop with Docker Compose (for PostgreSQL)
- Git

A native PostgreSQL 18+ instance also works if you prefer not to use Docker.

## Setup

### 1. Environment variables

Copy the template and adjust the values:

```powershell
Copy-Item .env.example .env
```

`.env` is gitignored. Only `VITE_`-prefixed variables reach the browser, so
never put secrets there.

### 2. Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 3. PostgreSQL

```powershell
docker compose -f infra/docker-compose.yml up -d
```

Compose creates the `atlas` role and database from `.env`. If you run
PostgreSQL natively instead, create the same role and database and keep
`DATABASE_URL` in sync with it.

### 4. Migrations and bootstrap account

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
alembic upgrade head
python -m app.cli.bootstrap
```

The bootstrap command is idempotent. If the account does not exist yet, it
creates it without a password. Set or reset a password from the interactive CLI:

```powershell
python -m app.cli.password owner@atlas.local
```

The command prompts twice, validates the password, and revokes every existing
session for that account. Run it interactively; piped stdin is not supported on
Windows.

### 5. Frontend

```powershell
cd frontend
pnpm install
pnpm dev
```

Vite reads `VITE_API_URL` from the repository `.env` (configured through
`envDir`). It is set to `/api`, and the dev server proxies `/api` to the
backend on port 8000, so the browser sees a single origin just like production.
If it is unset, the client also falls back to `/api`. Start the backend first so
the Today, Projects, Tasks, and Inbox views can load data.

## Commands

| Task | Command |
|---|---|
| Run the backend | `cd backend; .\.venv\Scripts\Activate.ps1; uvicorn app.main:app --reload --port 8000 --loop app.core.loop:selector_loop_factory` |
| Backend tests | `cd backend; .\.venv\Scripts\Activate.ps1; pytest -v` |
| Apply migrations | `cd backend; .\.venv\Scripts\Activate.ps1; alembic upgrade head` |
| Roll back one migration | `cd backend; .\.venv\Scripts\Activate.ps1; alembic downgrade -1` |
| Create or confirm the bootstrap account | `cd backend; .\.venv\Scripts\Activate.ps1; python -m app.cli.bootstrap` |
| Set or reset an account password | `cd backend; .\.venv\Scripts\Activate.ps1; python -m app.cli.password <email>` |
| Run the frontend | `cd frontend; pnpm dev` |
| Frontend checks | `cd frontend; pnpm build; pnpm lint; pnpm test` |
| Run the desktop wrapper | `cd desktop; pnpm install; pnpm start` |

psycopg's async driver cannot use Windows' default Proactor event loop, so the
backend command selects a selector loop explicitly. Linux deployments use a
selector loop by default and do not need the flag.

Backend tests use an isolated `atlas_test` database and never touch `atlas`.
Create it once:

```powershell
docker compose exec db createdb -U atlas atlas_test
```

With a native PostgreSQL server, run `createdb -U atlas atlas_test` instead.
Set `TEST_DATABASE_URL` to override the test connection. Tests apply migrations
automatically.

`GET /health` reports liveness. `GET /health/db` checks the database connection
and returns `503` when it is unavailable.

## Accounts

- Register and sign in at `/register` and `/login`. Passwords are hashed with
  Argon2id and must be 12–128 characters.
- Sessions use an HttpOnly, SameSite=Lax cookie. The token is hashed in the
  database, expires after 14 days, and is never stored in `localStorage`.
- Every query is scoped to the signed-in account. Another account's resources
  return the same not-found response as missing resources.
- Login and registration are rate-limited. Limits are held in process memory,
  so they reset on restart or a free-tier cold start.
- Registration is open. Set `REGISTRATION_INVITE_CODE` to require an invite
  code before an account is created.
- Destructive actions and sign-out live on the Account page. Use the CLI
  command above for password resets; there is no email reset in this scope.
- Deleting an account is permanent and requires typing the signed-in email and
  the account password. It removes that account's projects, tasks, ideas,
  plans, outcomes, settings, focus sessions, reflections, and auth sessions;
  other accounts are untouched.

## Idea Inbox

- The Inbox (`/inbox`) captures an idea with a title and an optional note,
  without turning it into a project immediately.
- Parked ideas can be promoted, which creates a project titled after the idea
  and links the two. Promotion defaults to `Planned` so the active-project
  limit never blocks it; you can choose another status in the dialog.
- Discarding keeps the idea in History until you delete it permanently.
  Permanently deleting an idea never deletes its linked project.

## Data export

- The Account page downloads a JSON bundle and per-entity CSV files.
- The JSON bundle contains the account email, commitment settings and
  preferences, projects, tasks, ideas, daily plans with their items, daily
  outcomes, focus sessions, focus interruptions, reflections, notification
  settings and logs, and calendar feed status. It carries `schema_version`
  `"1.2"` and an `exported_at` timestamp and never includes password hashes,
  session tokens, calendar feed tokens, or bot tokens.
- CSV exports cover projects, tasks, ideas, daily plans, plan items, daily
  outcomes, focus sessions, focus interruptions, reflections, and notification
  logs. Rows are ordered by id (or by date for plans, outcomes, and
  reflections) so repeated exports are stable.
- Exports are read-only and scoped to the signed-in account. There is no import
  endpoint.

## Daily planning

- Today holds the current plan: add tasks, set planned minutes, choose exactly
  one most important task (MIT), and declare a rest day.
- A task can appear only once per plan. Plan items snapshot the task title and
  planned minutes, so history stays readable after a task is renamed or deleted.
- Past and future dates are viewable at `/plan/:date`. Past plans are read-only.
- Carry-forward copies unfinished items from the most recent earlier plan into
  today. It never changes the earlier plan.
- Workload is a soft warning. Planned minutes above the configured daily capacity
  are highlighted but never blocked.
- Commitments: new `Active` projects beyond the configured limit are blocked;
  edits, completion, and deletion are always allowed. Defaults: 3 active
  projects, 180 planned minutes per day. Both are adjustable in Overview.
- Momentum is off by default. When enabled, a day counts when its MIT is done or
  a rest day is declared; a banked freeze covers one missed planned day. Freezes
  accrue one per five completed planned tasks, capped at three. The streak is
  private and never shown publicly.
- Subtasks are one level deep. They inherit their parent's project, their
  estimate is ignored in planning while subtasks exist, and completing all
  subtasks never completes the parent automatically.

## Focus sessions

- The Focus page (`/focus`) starts a session against one open task. A planned
  duration is optional; there is no fixed Pomodoro schedule.
- A session can be paused, resumed, finished, or abandoned. Paused time is
  excluded from actual focus time. Completing or abandoning requires
  confirmation or a closing note step, and finished sessions are read-only.
- At most one session can be open per account. The active session is stored on
  the server, so refreshing or signing in elsewhere keeps the timer accurate.
- Interruptions can be logged while a session is active or paused, with a
  category (internal, external, break, other) and an optional note.
- When a planned duration is set, the timer counts down. At zero the countdown
  stops and switches to an extra-time counter (`+mm:ss`) while the session
  stays active until you finish it. Extra time is derived from the saved
  planned and actual durations, shown in the finish confirmation, session
  summary, focus history, and desktop overlay.
- A floating timer stays visible across navigation while a session is open and
  offers pause/resume, the current countdown or extra time, plus a link back to
  Focus.
- The session summary shows planned versus actual focus time and any extra
  time. Overview lists completed focus minutes and focus time by project for
  the selected period.
- The weekly review reports completed/abandoned sessions, planned versus actual
  minutes, interruptions by category, task completion counts, plan and MIT
  counts, reflections written, recurring blockers/distractions normalized across
  at least two reflection days, time by task, and deterministic insights.

## Desktop app and always-on-top timer

The optional Electron wrapper in `desktop/` loads the same-origin ATLAS web app
in a desktop window and adds a small, frameless, always-on-top focus timer
window. It is a shell around the web app; accounts, sessions, and data stay on
the backend.

```powershell
cd desktop
pnpm install
pnpm start
```

- By default the desktop app opens `https://atlas-u2ib.onrender.com`. To point
  it at a local frontend, set `ATLAS_URL` before starting, for example
  `$env:ATLAS_URL = 'http://localhost:5173'; pnpm start` (start the backend and
  frontend first).
- Sign in in the main window. The overlay uses the same origin, so it shares
  the existing HttpOnly session cookie and does not store credentials itself.
- Closing the main window hides it to the system tray. The tray menu can open
  ATLAS, show or hide the focus timer, or quit the app. The main window's
  floating timer also has an **Overlay** button while a session is open.
- The overlay opens automatically when a focus session starts, stays above
  other applications, and shows the task title, countdown, or `+` extra time.
  It can pause/resume, finish after confirmation, open the main app, or be
  hidden with its close button. Finishing or abandoning the session hides it.
- The timer state is shared between windows, so pausing or finishing in either
  window updates both. The same timer UI is also available as a normal route
  at `/focus-overlay` for browser use.
- Packaging uses `electron-builder`: `pnpm run pack` writes an unpacked build
  and `pnpm run dist` writes a portable Windows executable to `desktop/dist/`.
  Build output and `node_modules` are gitignored.

## Reflections

- Reflect (`/reflect`) has a Daily reflection view and a Weekly review view.
- Daily reflections are stored once per account and date. They capture
  completed work, blockers, distractions, and optional notes; at least one
  non-empty field is required.
- Unfinished tasks are read from that day's plan rather than stored again in the
  reflection. Past dates can be viewed, edited, and reflected on; future dates
  are rejected. Existing reflections can be deleted.
- The weekly view follows your preferred week start and account time zone.
  Previous weeks are available; future weeks are not. Blockers and distractions
  are split into lines, so one obstacle per line yields better recurring-obstacle
  counts.

## Calendar export and feed

- Calendar (`/calendar`) previews the next seven days of due dates and daily
  plans, grouped by day. It is a read-only view: no month grid, drag-and-drop,
  or two-way sync.
- `Download .ics` exports all-day events for tasks with due dates (including
  completed tasks) plus daily plan days (excluding rest days) as a downloadable
  `.ics` file. Due and planned days can be toggled independently. Event UIDs are
  stable per account and entity, and `SEQUENCE` increments only when an event's
  content changes.
- The calendar feed is inactive until you explicitly create it. The subscription
  URL is signed with `CALENDAR_FEED_SECRET`, shown masked by default in the UI
  with Reveal/Copy controls, and is never stored in plaintext. Rotating replaces
  the token and immediately invalidates the old link; turning the feed off
  disables it. Treat the URL like a password: anyone with it can see your
  calendar.
- Import the `.ics` file or feed URL into Google Calendar or Apple Calendar.
  Calendar apps refresh on their own schedule, so updates can take time to
  appear.

## Notifications

- Notifications are opt-in per account and use free channels only: ntfy
  (default) or Telegram (requires `TELEGRAM_BOT_TOKEN` on the server). Configure
  the channel, destination, quiet hours, daily cap, and trigger times in
  Settings under Notifications, then use **Send test notification**.
- Messages are generic and never include task titles. Four deterministic daily
  triggers run in your account time zone: missing daily plan, MIT not started,
  a generic count of open tasks due today, and end-of-day close-out when work is
  unfinished. Tasks can also opt in to a specific reminder date and time, which
  sends a generic message.
- Deliveries are deduplicated per account, event, and day. Quiet hours record
  skips instead of sending, and the daily cap limits sends per account per day.
  The notification log on Settings lists recent sent, skipped, and failed
  outcomes.
- Calendar feed tokens and Telegram bot tokens are redacted from server logs.
- The backend includes an in-process scheduler that dispatches due
  notifications every 60 seconds while the process is awake. On free-tier
  hosts that sleep when idle, also configure an external scheduler (for example
  a free cron service or GitHub Actions schedule) to call
  `POST /api/notifications/dispatch` with the header
  `X-Dispatch-Secret: <NOTIFICATION_DISPATCH_SECRET>` every few minutes. The
  endpoint returns a small summary and requires no session cookie. Set
  `NOTIFICATION_SCHEDULER_ENABLED=false` if you want only external dispatch.
  Free instances can take 30–90 seconds to wake, so an external request may
  time out on the first attempt; the next run will succeed.

## Deployment (Render + Neon)

The repository ships a single-origin deployment: FastAPI serves the built React
app, the API, and the health checks from one HTTPS origin.

1. Create a free Neon project and copy its connection string. Change the scheme
   to `postgresql+psycopg://` and keep `sslmode=require`; that value is
   `DATABASE_URL`.
2. Push the repository to GitHub, then create a Render Blueprint from
   `render.yaml`. It defines one free Docker web service built from
   `infra/Dockerfile`.
3. Set the values Render cannot generate:
   - `DATABASE_URL` — the Neon string from step 1.
   - `FRONTEND_ORIGIN` — the service URL, for example
     `https://atlas-u2ib.onrender.com` (exact origin, no trailing slash).
   - `BOOTSTRAP_EMAIL` — optional; defaults to `owner@atlas.local`.
   `SESSION_SECRET`, `CALENDAR_FEED_SECRET`, and
   `NOTIFICATION_DISPATCH_SECRET` are generated by the blueprint. Render's
   `RENDER_EXTERNAL_URL` is used automatically for calendar feed links; set
   `PUBLIC_BASE_URL` only if you use a custom domain.
   Optional server-level notification defaults (account Settings override
   these when set): `NTFY_TOPIC`, `TELEGRAM_BOT_TOKEN`, and
   `TELEGRAM_CHAT_ID`. Set `NOTIFICATION_SCHEDULER_ENABLED=false` if you only
   want external dispatch.
4. Deploy. The container runs `alembic upgrade head` on start, then Uvicorn
   binds `$PORT`. `/health` is the health check.
5. Create accounts through `/register`. To reset a password, run the CLI
   locally with the Neon connection string in `DATABASE_URL`:
   `python -m app.cli.password <email>`. Render's free web services do not
   provide shell or SSH access.

Notes:

- Render terminates TLS, and production cookies are Secure and HttpOnly.
- The container trusts Render's forwarded headers, so per-IP rate limits use
  the visitor's address rather than the proxy.
- The free web service sleeps when idle; the first request after a sleep can
  take roughly 30–60 seconds.
- Rate limits live in process memory, so they reset on restart or cold start.
  Sessions live in PostgreSQL and survive restarts.
- Neon may suspend idle compute; the first query after that can be slow.
- No paid service is required beyond the free Render and Neon plans.

## Not yet available

- Inline AI assistance (Milestone 6). AI is not part of the application yet;
  Ollama + Llama 3.2 will be a local, optional assistant behind the backend.

## Verification

A change is not complete until the relevant backend tests, frontend
build/lint/tests, and a manual smoke test pass. See `AGENTS.md` §8.
