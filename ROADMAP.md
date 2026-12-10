# ATLAS Implementation Roadmap

**Status:** Approved — v2, owner-confirmed 2026-12-10.  
**Product source of truth:** `requirements.md` (ATLAS SRS v1.1, Scope Revision).  
**Engineering conventions:** `AGENTS.md`.  
**Scope:** Single developer, Windows, incremental delivery, modular monolith, multi-account with isolated data.  
**Non-goals:** Microservices, premature agent orchestration, shared workspaces, paid services, mobile native apps, two-way calendar sync.

> This roadmap is a planning document. It does not approve new product requirements. Where this roadmap and `requirements.md` disagree, `requirements.md` wins.

---

## 1. Requirements alignment

`requirements.md` v1.1 defines seven milestones. This roadmap follows that sequence. The 2026-12-10 revision added multi-account authentication, subtasks, plan history, planned-duration focus sessions, commitment guards, momentum, the Idea Inbox, export, and ICS calendar export.

| Milestone | SRS coverage | Status |
|---|---|---|
| M1 — Application Foundation | SRS M1 | Committed |
| M2 — Planning, Subtasks, Commitment Guard | SRS M2 | Committed |
| M3 — Accounts, Idea Inbox, Export | SRS M3 | Committed |
| M4 — Focus and Review | SRS M4 | Committed |
| M5 — Calendar Export | SRS M5 | Committed |
| M6 — AI Integration (inline) | SRS M6 | Committed |
| M7 — Refinement | SRS M7 | Committed |

### Candidate items (not approved)

| Candidate | Status |
|---|---|
| Mobile notifications (ntfy/Telegram) | Candidate; see §6 for execution guidance |
| Two-way calendar sync | Candidate; current scope is ICS only |
| Personal productivity pattern analysis | Candidate after M6 |
| Monthly reviews | Candidate; weekly review ships in M4 |
| Adaptive planning based on energy | Candidate; requires energy data |
| Shared workspaces / collaboration | Out of scope; requires explicit approval |
| Deeper AI capabilities | Candidate after M6 |

---

## 2. Roadmap at a glance

| Milestone | Goal | Primary outcome | Depends on |
|---|---|---|---|
| M1 | Foundation | Account-scoped React + FastAPI + PostgreSQL app with project/task CRUD | Decisions, toolchain |
| M2 | Planning | Daily plans with history, subtasks, guards, momentum | M1 |
| M3 | Accounts and ownership | Multi-account login, isolation, Idea Inbox, export | M2 |
| M4 | Execution and reflection | Planned-duration focus sessions, interruptions, weekly review | M1–M3 |
| M5 | Calendar visibility | ICS export and tokenized feed | M1–M3 |
| M6 | AI assistance | Inline, validated proposals with approval | M1–M5, Ollama |
| M7 | Refinement | Reliability, performance, backup, polish | M1–M6 |

**Delivery rule:** Finish and verify one milestone before starting the next. For a solo developer, sequential delivery is the only safe option.

---

## 3. Cross-milestone principles

- **Vertical slices:** database → backend → API → frontend → tests.
- **One logical feature at a time.**
- **No big-bang rewrite.** Keep the legacy ANCHOR prototype untouched.
- **Commit after each verified task.**
- **Tests before “done”.**
- **Documentation only when required.** Keep `README.md` and the SRS current.
- **No microservices.**
- **AI is last.** No AI before M6; no AI on the critical path.
- **Local-first.** Ollama, local PostgreSQL, no paid services.
- **Account scoping is non-negotiable.** Every query filters by the authenticated account once auth lands.
- **Scope control:** if a request is not in the SRS, flag it and ask.

### Confirmed decisions (2026-12-10)

| Decision | Confirmed value |
|---|---|
| Deployment model | Multi-account with isolated personal workspaces |
| Authentication | Session cookies + Argon2id; login UI in M3 |
| M1 schema | `users`, `sessions`, `projects`, `tasks`; bootstrap account; no login UI |
| Calendar | ICS export + tokenized feed only; no two-way sync |
| Milestone order | Planning first; auth before any network exposure |
| Subtasks | Optional, one level only |
| Task breakdown in M2 | Smaller tasks or one-level subtasks; no nested trees |
| Plan storage | `daily_plans` + `daily_plan_items` with title/minute snapshots; past plans read-only |
| Carry-forward | Creates new items; never mutates history |
| MIT | Exactly one per plan |
| Portfolio guard | Hard block on new Active projects beyond limit (default 3); archive/hold/park alternatives |
| Workload guard | Soft warning; never blocks |
| Momentum | Opt-in; day kept if MIT done, rest day declared, or freeze applied |
| Freeze tokens | +1 per 5 completed planned tasks; bank cap 3; auto-applied |
| Focus sessions | Planned duration, task link, pauses, server-persisted active session, floating timer |
| Export | JSON bundle + per-entity CSV; M3 |
| AI surface | Inline actions only; no chat page; proposals require approval |
| Notifications | Candidate only; ntfy/Telegram if approved later |
| DB style | Async SQLAlchemy + psycopg 3 |
| Project deletion | `ON DELETE SET NULL` for tasks |
| Package manager | pnpm |
| Ports | Backend 8000, frontend 5173, PostgreSQL 5432 |

---

# Milestone 1 — Application Foundation

## Goal

Build a functional, account-scoped foundation: React shell, dashboard, project/task CRUD, PostgreSQL persistence, FastAPI backend, Alembic migrations, tests, and setup documentation.

**Completion criterion:** A user can create, view, update, and delete projects and tasks through the frontend, persisted in PostgreSQL, with every row owned by an account.

## Features

- Responsive application shell and navigation.
- M1 navigation: Dashboard, Projects, Tasks.
- Later sections shown as “coming soon” or disabled.
- Simplified dashboard: active projects, tasks requiring attention, overdue tasks, recent projects, completion progress, quick create.
- Project CRUD: title, description, status, priority, start date, target date, timestamps.
- Task CRUD: title, description, optional project, status, priority, due date, estimated minutes, timestamps, completed timestamp.
- Standalone tasks supported.
- Project-task association and project detail view.
- Global task list.
- Validation and meaningful errors.
- `/health` and `/health/db`.
- User-scoped schema and a bootstrap account.

**Not in M1:** login UI, subtasks, plans, focus, momentum, export, calendar, AI, notifications.

## Technical components

**Frontend:** React + TypeScript + Vite, router, layout shell, Dashboard/Projects/Project Detail/Tasks pages, forms, empty/error states, typed API client, shared types, responsive CSS.

**Backend:** FastAPI app factory, Pydantic Settings, async SQLAlchemy session, models (`User`, `Session`, `Project`, `Task`), Pydantic v2 schemas, routers, services, CORS for the local frontend.

**Database:** PostgreSQL via Docker Compose, initial Alembic migration, ownership indexes, nullable `project_id`, timestamps.

**Infrastructure:** `infra/docker-compose.yml`, `.env.example`, pinned `backend/requirements.txt`, root `README.md`, Git baseline.

## Dependencies

- Approved `requirements.md` v1.1 and `AGENTS.md`.
- Docker Desktop, Python venv, Node.js + pnpm, Git.
- Baseline commit (done).
- No auth UI, AI, or external services.

## Tasks in implementation order

1. **Baseline (done):** Git init, baseline commit, `requirements.txt`, `.env.example`, `README.md`, `.gitignore`.
2. **Backend skeleton:** `app/` package, settings, DB session, declarative base, app factory, `GET /health`.
3. **PostgreSQL infrastructure:** `infra/docker-compose.yml`, healthcheck, named volume, `GET /health/db`.
4. **Models and migration:** `users`, `sessions`, `projects`, `tasks`; `user_id` ownership; nullable `project_id`; timestamps; indexes; Alembic config; verify upgrade/downgrade.
5. **Bootstrap account:** seed script or startup command that creates the default account without a login UI.
6. **Pydantic schemas:** Create/Update/Read for projects and tasks; validation for titles, enums, dates, estimates.
7. **Project CRUD API:** list, create, read, update, delete; `ON DELETE SET NULL`; 404/422.
8. **Task CRUD API:** list, create with optional `project_id`, read, update, delete; completed_at transitions.
9. **Backend tests:** CRUD, 404, 422, standalone tasks, deletion policy, ownership scoping, health.
10. **Frontend shell:** router, layout, navigation, coming-soon states, responsive layout.
11. **API client and types:** `VITE_API_URL`, typed project/task operations, consistent errors.
12. **Dashboard:** active projects, attention/overdue tasks, recent projects, progress, quick create.
13. **Projects UI:** list, create, edit, delete, detail with tasks, confirmation.
14. **Tasks UI:** global list, create, edit, delete, status changes, project assignment, due date/priority.
15. **Integration:** CORS, loading/empty/error states, form validation, persistence after refresh.
16. **Frontend tests:** forms, task interactions, API client with mocks.
17. **Documentation and end-to-end verification.**

## Acceptance criteria

1. Frontend starts.
2. Backend starts.
3. PostgreSQL runs through Docker Compose.
4. Backend connects to PostgreSQL.
5. Migrations run.
6. Projects CRUD works.
7. Tasks CRUD works.
8. Tasks can be associated with projects.
9. Changes persist.
10. Invalid input handled.
11. API tests exist.
12. Documented setup works.
13. No paid service required.
14. Every row is owned by an account.
15. Standalone tasks work.
16. Project deletion sets tasks to standalone.
17. Unimplemented nav items are marked.
18. Layout works on desktop and mobile.

## Testing strategy

- pytest + httpx against an isolated test database.
- CRUD success, 404, 422, standalone tasks, deletion policy, ownership scoping, health.
- Alembic upgrade and downgrade.
- Vitest + RTL for forms, interactions, API client.
- Manual CRUD walkthrough and refresh persistence.

## Definition of done

- All acceptance criteria pass.
- Backend and frontend tests pass.
- Build and lint pass.
- Migrations upgrade/downgrade.
- Documented setup works from a clean shell.
- No secrets committed.
- Legacy prototype untouched.
- Changes committed.

---

# Milestone 2 — Planning, Subtasks, Commitment Guard

## Goal

Help the user decide what to work on today, keep an honest plan history, split work into doable chunks, and protect the portfolio without punishing them.

## Features

- Daily plans per date with history.
- Select tasks for the day.
- Exactly one MIT.
- Workload estimate and soft capacity warning.
- Explicit carry-forward of unfinished items.
- One-level optional subtasks.
- Portfolio guard on new Active projects.
- Opt-in momentum with freeze tokens and rest days.
- Today’s priorities on the dashboard.
- Manual breakdown into smaller tasks or subtasks.

## Technical components

**Backend:** models `DailyPlan`, `DailyPlanItem`, `CommitmentSettings`, `DailyOutcome`; `tasks.parent_task_id`; services for planning, carry-forward, workload, guards, momentum; endpoints.

**Frontend:** Daily Plan page, task selection, MIT control, workload summary, carry-forward, subtask UI, guard messaging, momentum status, dashboard integration.

**Data:** plan items snapshot `task_title` and `planned_minutes`; past plans read-only; carry-forward creates new items.

## Dependencies

- M1 complete.
- Confirmed limit defaults: active projects = 3; daily capacity configurable.
- Confirmed momentum rates: 1 freeze per 5 completed planned tasks, bank cap 3.

## Tasks in implementation order

1. Confirm default limits and capacity settings.
2. Migration: daily plans, plan items, commitment settings, daily outcomes, `parent_task_id`.
3. Schemas and validation.
4. Plan service: create/open, add/remove items, snapshots.
5. MIT selection and uniqueness.
6. Workload calculation and soft warning.
7. Carry-forward service.
8. Subtask rules and parent progress.
9. Portfolio guard service and alternatives.
10. Momentum and freeze ledger.
11. Daily Plan UI.
12. Subtask UI.
13. Dashboard “Today’s priorities”.
14. Backend and frontend tests.
15. Documentation.

## Acceptance criteria

- A plan can be created for a date.
- Tasks can be added/removed.
- Exactly one MIT.
- Workload warning appears when over capacity.
- Carry-forward moves unfinished items without duplicates.
- Past plans are read-only.
- Subtasks work; parent progress is visible; parents are not auto-completed.
- Creating a new Active project beyond the limit is blocked with clear alternatives.
- Momentum is off by default; when enabled, days are kept by MIT, rest day, or freeze.
- Invalid input handled.
- Responsive.

## Testing strategy

- Backend: plan creation, MIT uniqueness, workload, carry-forward, snapshots, subtask depth, guards, momentum/freeze.
- Frontend: selection, MIT, carry-forward, subtask interactions, guard messaging.
- Manual: two consecutive days for carry-forward; over-limit project creation; freeze on a missed day.
- Regression: M1 CRUD.

## Definition of done

- Acceptance criteria pass.
- Tests pass.
- History preserved.
- No duplicate plan items.
- Documentation updated.
- Committed.

---

# Milestone 3 — Accounts, Idea Inbox, Export

## Goal

Secure the application for multi-account use, isolate data, capture ideas without abandoning current work, and give the user ownership of their data.

## Features

- Registration, login, logout, current account.
- HttpOnly session cookies; Argon2id hashing.
- Per-account isolation and protected routes.
- Login/registration UI.
- Idea Inbox: capture, park, promote, discard.
- Data export: JSON bundle and per-entity CSV.
- Account deletion.
- CLI password reset.
- Login rate limiting.

## Technical components

**Backend:** `users`, `sessions`, auth dependency, auth service, ideas model/service, export service, account deletion, rate limiting.

**Frontend:** login/register pages, auth context, protected routes, logout, Inbox page, export controls, account settings.

**Security:** HTTPS required beyond localhost; no token in `localStorage`; feed/notification secrets in env.

## Dependencies

- M1 and M2 complete.
- Deployment decision if the app will be reachable from a phone or tunnel.
- `SESSION_SECRET` configured.

## Tasks in implementation order

1. Finalize auth model and session lifetime.
2. Migration: `users`, `sessions`, `ideas`; enforce `user_id` ownership.
3. Auth service: register, login, logout, current user, hashing, rate limiting.
4. Auth dependency and route protection.
5. Isolation tests with two accounts.
6. Login/register UI and route guards.
7. Idea Inbox model, service, endpoints.
8. Inbox UI and promotion flow.
9. Export service: JSON bundle and CSV.
10. Export UI and download handling.
11. Account deletion and CLI reset.
12. Frontend and backend tests.
13. Documentation, including deployment/HTTPS notes.

## Acceptance criteria

- Registration and login work.
- Sessions use HttpOnly cookies and expire.
- Unauthenticated requests get 401.
- Two accounts cannot see each other's data.
- Ideas can be captured, parked, promoted, and discarded.
- Export produces a complete, restorable JSON bundle.
- CSV export works per entity.
- Account deletion removes only that account's data.
- Rate limiting works.

## Testing strategy

- Auth success/failure, 401, session expiry.
- Cross-account isolation for every resource.
- Export completeness and shape.
- Idea promotion and deletion.
- Manual two-account walkthrough.
- Regression: M1–M2.

## Definition of done

- Acceptance criteria pass.
- Isolation tests pass.
- Export verified by re-import or inspection.
- No secrets logged.
- Documentation updated.
- Committed.

---

# Milestone 4 — Focus and Review

## Goal

Help the user execute planned work and reflect constructively, with task-linked time data for later analysis.

## Features

- Select a task and set a planned session duration.
- Start, pause, resume, finish.
- Actual duration excludes pauses.
- Server-persisted active session.
- Floating timer across navigation.
- Interruption recording.
- Session summary.
- Daily reflection: completed work, blockers, distractions, unfinished tasks.
- Weekly progress summary and recurring obstacles (deterministic).
- Task-linked time data.

## Technical components

**Backend:** `focus_sessions`, `focus_interruptions`, `reflections`; services; endpoints; active-session handling.

**Frontend:** Focus page, timer controls, floating timer, interruption capture, summary, Reflections page, weekly view.

**Data:** planned vs actual minutes, pauses, interruption categories, reflection date unique per account.

## Dependencies

- M1–M3 complete.
- Planned tasks and subtasks available.

## Tasks in implementation order

1. Confirm session and reflection fields.
2. Migration: focus sessions, interruptions, reflections.
3. Schemas and validation.
4. Session lifecycle service: start, pause, resume, finish, abandon.
5. Active-session endpoint and persistence.
6. Interruption recording.
7. Focus UI and floating timer.
8. Reflection service and endpoints.
9. Reflections UI.
10. Weekly summary and recurring obstacle queries.
11. Dashboard integration.
12. Backend and frontend tests.
13. Documentation.

## Acceptance criteria

- A session can be started, paused, resumed, and finished.
- Actual duration excludes pauses.
- Active session survives refresh.
- Floating timer remains visible across navigation.
- Interruptions recorded.
- Session summary shown.
- Daily reflection captures completed work, blockers, distractions, unfinished tasks.
- Weekly summary shows deterministic counts and recurring obstacles.
- Tone is constructive.
- Data persists.
- Responsive.
- No AI or notifications required.

## Testing strategy

- Session lifecycle, pause math, active-session persistence, interruption recording.
- Reflection CRUD and weekly aggregation.
- Frontend timer and reflection form tests.
- Manual full session and reflection cycle.
- Regression: M1–M3.

## Definition of done

- Acceptance criteria pass.
- Tests pass.
- Weekly summary verified with sample data.
- No fixed Pomodoro imposed.
- Documentation updated.
- Committed.

---

# Milestone 5 — Calendar Export

## Goal

Make planned and due work visible in the user's calendar without two-way synchronization.

## Features

- ICS file download.
- Tokenized ICS feed for subscription.
- Stable event identifiers.
- Sequence increments on updates.
- Token rotation/revocation.
- All-day events for due dates and planned dates.

## Technical components

**Backend:** calendar service, ICS serialization, token validation, feed endpoint.

**Security:** feed token is a secret; never logged; revocable.

## Dependencies

- M1–M3 complete (auth required for the feed token).
- Decision on reachability: manual import or private tunnel/VPN.

## Tasks in implementation order

1. Confirm which dates become events (due date, planned date, or both).
2. ICS generation with stable UIDs and sequence.
3. Download endpoint.
4. Tokenized feed endpoint.
5. Token rotation.
6. Tests for ICS shape and token validation.
7. Documentation for importing and subscribing.

## Acceptance criteria

- ICS downloads and imports into a calendar client.
- The feed updates when tasks change.
- Stable UIDs prevent duplicates.
- Invalid or revoked tokens are rejected.
- Token never appears in logs.
- No two-way sync.

## Testing strategy

- ICS parsing tests.
- Token validation and rotation.
- Manual import/subscription in at least one calendar client.
- Regression: M1–M4.

## Definition of done

- Acceptance criteria pass.
- Tests pass.
- Documentation covers reachability and privacy.
- Committed.

---

# Milestone 6 — AI Integration

## Goal

Add contextual, inline AI assistance with explicit approval and strict backend validation.

## Features

- Ollama + Llama 3.2 integration.
- Backend AI service and context assembly.
- Natural-language task creation proposals.
- Task breakdown proposals.
- Daily planning recommendations.
- Priority rationale.
- Reflection assistance.
- Progress summaries.
- Competing-project and distraction suggestions.
- Approval workflow: propose → review → approve/reject → backend applies.

**AI surface:** inline actions only. No general chat page.

## Technical components

**Backend:** AI service, Ollama client, context retrieval, proposal schemas, validation, proposal application, `ai_proposals` persistence (structured only), timeout/retry handling.

**Frontend:** inline AI actions, proposal review, approve/reject, loading/timeout/error states.

**Testing:** mocked Ollama; no live model in CI.

## Dependencies

- M1–M5 complete.
- Ollama installed; Llama 3.2 pulled.
- Hardware/performance expectations confirmed.
- Confirmed data trustworthy.

## Tasks in implementation order

1. Confirm Ollama URL, model, timeout, and hardware expectations.
2. AI configuration and client wrapper.
3. AI health check.
4. Deterministic context assembly with token budget.
5. Proposal schemas and validation.
6. Error, timeout, and malformed-response handling.
7. Task creation and breakdown proposals.
8. Daily plan and priority proposals.
9. Reflection and progress proposals.
10. Inline UI and approval flow.
11. Backend apply-on-approval.
12. Mocked tests and validation tests.
13. Manual local Ollama test.
14. Documentation and limitations.

## Acceptance criteria

- AI uses curated context.
- AI produces proposals only; no automatic changes.
- Every proposal can be approved or rejected.
- Approved changes are validated before persistence.
- Malformed/timeout/failed responses handled.
- Frontend never calls Ollama.
- AI has no unrestricted database access.
- No paid AI API.
- AI does not invent progress, shame the user, or push new projects.
- Core workflows work without AI.
- Automated tests do not need a live model.

## Testing strategy

- Mocked Ollama unit tests.
- Schema validation and repair retry.
- Context assembly tests.
- Approval workflow: approve persists; reject does not.
- Manual Ollama test.
- Regression: M1–M5.

## Definition of done

- Acceptance criteria pass.
- Mocked tests pass.
- Manual Ollama test documented.
- No automatic mutation.
- Documentation covers setup and limitations.
- Committed.

---

# Milestone 7 — Refinement

## Goal

Improve usability, reliability, performance, and documentation after the core milestones.

## Features

- UI refinements from real use.
- Performance and indexes.
- Additional tests.
- Better error handling and recovery.
- Backup and recovery verification.
- Accessibility and responsive improvements.
- Documentation updates.
- Optional notifications, only if approved.
- Final review.

## Technical components

- No new architecture.
- Targeted indexes and query improvements.
- Error boundaries and API error responses.
- Backup/recovery notes or scripts.
- Test coverage improvements.

## Dependencies

- M1–M6 complete.
- A prioritized list of observed issues.

## Tasks in implementation order

1. Collect issues and feedback.
2. Prioritize by impact and risk.
3. Implement UI/UX refinements.
4. Add performance indexes and query fixes.
5. Improve error handling and recovery.
6. Add missing tests.
7. Document backup and recovery.
8. Update setup and usage docs.
9. Final end-to-end review.
10. Commit the verified state.

## Acceptance criteria

- No critical or high-severity bugs.
- Core flows reliable.
- Tests pass.
- Setup docs accurate.
- Backup/recovery documented.
- Performance acceptable for personal use.
- Accessibility and responsive behavior verified.
- No paid service required.

## Testing strategy

- Full regression suite.
- Manual end-to-end review.
- Performance smoke test.
- Accessibility and responsive checks.
- Backup/recovery verification.

## Definition of done

- Acceptance criteria pass.
- Regression tests pass.
- Docs complete.
- No known blocker.
- Committed.

---

## 4. Mobile notifications — execution guidance (candidate)

Not committed. If approved, the cheapest reliable path is **ntfy**:

1. Install the ntfy app; subscribe to a long random topic.
2. Add `NTFY_SERVER` and `NTFY_TOPIC` to `.env`; treat the topic as a secret.
3. Add a `NotificationService` using the existing `httpx` dependency.
4. Send only deterministic triggers: missing plan, MIT not started, due-today, close-out.
5. Run an `asyncio` dispatch loop in FastAPI's lifespan every few minutes.
6. Deduplicate with a `notifications_log` table.
7. Respect quiet hours and a daily cap.
8. Send generic text on public topics; self-host or use Telegram for task titles.
9. Mock outbound calls in tests.
10. Build it only after auth and a deliberate exposure decision.

Telegram and email are viable alternatives behind the same interface. Do not add notifications before M7.

---

## 5. Key risks and decisions

| Item | Risk | Decision / mitigation |
|---|---|---|
| Seven milestones | Scope expansion beyond the original five | Ship thin, verify each milestone, do not parallelize |
| Auth retrofit | Late auth requires touching every query | Add `user_id` in M1; auth in M3 before exposure |
| Network exposure | Phone/calendar access expands the attack surface | Tailscale or authenticated tunnel; HTTPS; no direct public Uvicorn |
| Momentum streak | Can become punitive or hollow | Opt-in, quiet, freezable, no public leaderboard |
| Portfolio guard | Hard block may frustrate | Narrow scope (new Active projects only) plus archive/hold/park alternatives |
| Local LLM JSON | Llama 3.2 may produce malformed output | Schema-constrained output, one repair retry, timeout, manual fallback |
| Plan snapshots | History can drift from live tasks | Snapshot title/minutes; read-only past plans |
| Subtasks | One level may feel limiting | Keep one level; revisit only with explicit approval |
| ICS reachability | Calendar clients cannot reach localhost | Manual import first; tokenized feed via tunnel |
| Notifications | Built and ignored | Candidate only; build after a repeated real miss |
| Python 3.14 | Library lag | Pinned dependencies, early tests |
| Legacy prototype | Confusion with target architecture | Reference only; do not extend |

---

## 6. Change log

| Date | Change |
|---|---|
| 2026-12-05 | Initial roadmap approved; M1–M5; single-user; decisions confirmed. |
| 2026-12-10 | Scope revision: multi-account auth, one-level subtasks, plan history, planned-duration focus, guards/momentum, Idea Inbox, export, ICS calendar, inline AI; milestones renumbered M1–M7. |
