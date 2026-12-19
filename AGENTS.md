# AGENTS.md — ATLAS Engineering Instructions

**Status:** Permanent instructions for AI coding agents working on ATLAS.  
**Product source of truth:** `requirements.md` (ATLAS SRS, v1.3 Experience Decisions).  
**Engineering conventions:** This file.  
**Conflict rule:** If this file and `requirements.md` disagree, `requirements.md` wins. Stop and ask rather than guessing.

> Read this file and `requirements.md` before making any change.  
> `ROADMAP.md` holds the milestone roadmap; it does not override the SRS.  
> The retired `implementation_plan.md` must not be recreated.  
> `requirement.txt` is a legacy Streamlit pip pin, not the product requirements.

---

## 1. Project Purpose and Objectives

ATLAS is a personal productivity, focus, and accountability web application with isolated per-account workspaces. It helps the user:

- Define goals and organize them into projects.
- Break projects into actionable tasks.
- Decide what to work on next.
- Work with fewer distractions.
- Review progress and identify obstacles.
- Adjust plans and build sustainable habits.

ATLAS is not a generic task manager or a conversational chatbot. It is a practical personal working system.

**Product principles:**
- Clarity over complexity.
- Action over planning.
- Realistic productivity.
- User control.
- Accountability without punishment.
- Minimal distractions.
- AI as an assistant, not a replacement for user judgment.

**Milestone 1 objective:** Build a functional foundation: application shell and navigation, dashboard, project/task CRUD, a user-scoped data model with a bootstrap account, PostgreSQL persistence, FastAPI backend, React frontend, Alembic migrations, validation/error handling, automated tests, and setup documentation.

**Milestone 1 completion criterion:** A user can create, view, update, and delete projects and tasks through the frontend, with changes persisted in PostgreSQL and every row owned by an account.

**Milestones:**

| Milestone | Focus |
|---|---|
| M1 | Application foundation: shell, dashboard, project/task CRUD, user-scoped schema, PostgreSQL, FastAPI, React, migrations, tests, docs |
| M2 | Daily planning with history, Today/Overview views, optional one-level subtasks, portfolio/workload guards, opt-in momentum with a private streak |
| M3 | Accounts and access, Idea Inbox, JSON/CSV export |
| M4 | Focus sessions with planned durations, reflections, weekly review |
| M5 | ICS calendar export and free notifications (ntfy/Telegram) |
| M6 | Inline AI assistance (Ollama + Llama 3.2) |
| M7 | Refinement, reliability, performance, docs |

**AI is not part of M1.** Do not add AI, Ollama, Llama, or AI-related endpoints before M6.

---

## 2. Confirmed Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React + TypeScript + Vite |
| Frontend package manager | pnpm (existing `pnpm-lock.yaml`) |
| Desktop wrapper (optional) | Electron shell loading the same-origin web app |
| Backend | Python + FastAPI + Pydantic v2 |
| Database | PostgreSQL |
| ORM | SQLAlchemy 2.0 |
| Migrations | Alembic |
| DB driver | psycopg 3 |
| Authentication | Session cookies + Argon2id |
| Calendar export | ICS |
| Notifications | ntfy or Telegram (free) |
| Infrastructure | Docker Compose for PostgreSQL |
| Local services | FastAPI and React run locally during development |
| Environment | Windows, solo developer |
| Backend tests | pytest + httpx |
| Frontend tests | Vitest + React Testing Library |
| Version control | Git |
| AI (M6) | Ollama + Llama 3.2, local inference |

**Rules:**
- Do not replace these technologies without explicit owner approval.
- Do not add a new framework, state manager, UI library, ORM, or database without justification and approval.
- Prefer free and open-source tools. No mandatory paid API, subscription, or commercial service.
- Keep dependencies minimal. Do not add a package for something the standard library or existing dependencies already handle.
- The confirmed AI model is **Ollama + Llama 3.2**. AI remains a Milestone 6 concern and must not enter earlier milestones.

---

## 3. Repository Architecture

**Authoritative files:**
- `requirements.md` — product source of truth.
- `AGENTS.md` — engineering instructions (this file).
- `ROADMAP.md` — milestone roadmap (planning only; not a requirement source).
- `.env.example` — committed configuration template with placeholders.
- Alembic migrations — versioned database history.

**Retired / legacy:**
- `implementation_plan.md` — retired and replaced by `ROADMAP.md`. Do not recreate it.
- `app.py`, `database.py`, `requirement.txt`, `data/anchor.db` — legacy Streamlit/SQLite prototype, branded ANCHOR. Treat as reference only. Do not extend it, and do not delete it without explicit owner approval.
- `.claude/` and `.agents/` contain broken Streamlit skill symlinks. Ignore them. Do not create duplicate rule files (`CLAUDE.md`, `.cursorrules`, etc.); `AGENTS.md` is the single instruction file.

**Target structure:**

```text
atlas/
  AGENTS.md
  requirements.md
  ROADMAP.md                 # milestone roadmap
  README.md                  # setup and development instructions
  .env.example
  .gitignore
  backend/
    .venv/                   # local only, gitignored
    app/
      main.py                # FastAPI app factory / entry point
      core/config.py         # Pydantic Settings
      db/session.py          # engine + session factory
      db/base.py             # declarative base
      models/                # SQLAlchemy models
      schemas/               # Pydantic v2 schemas
      api/                   # routers and dependencies
      services/              # business logic
    alembic/
    alembic.ini
    requirements.txt         # pinned backend dependencies
    tests/
  frontend/
    src/
      pages/
      components/
      services/api.ts
      types/
    ...
  desktop/                   # optional Electron wrapper and focus overlay
    main.cjs
    preload.cjs
    assets/
  infra/
    docker-compose.yml       # PostgreSQL only
  data/                      # legacy SQLite, gitignored
```

**Architecture rules:**
- Modular monolith. No microservices.
- Backend layers: routes → services → models. Keep business logic out of route handlers.
- Frontend layers: pages → components → services/types.
- Authentication is a backend boundary: every request resolves the current account before reaching a service.
- Keep account scoping in the service/query layer; never trust a `user_id` supplied by the client.
- Keep AI, calendar export, and data export behind dedicated services.
- Deployment is free-tier friendly: prefer one service that serves the built frontend so cookies stay same-origin.
- Use HTTPS and exact-origin CORS in any public deployment.
- Never expose Uvicorn directly to the public internet without TLS and authentication.
- PostgreSQL is the target database. The SQLite prototype is not the target.
- Only PostgreSQL runs in Docker. FastAPI and React run locally.
- Keep the root clean. Do not add unnecessary files or documentation.

---

## 4. Coding Standards

- Inspect the repository before changing it; never assume it is empty.
- Preserve existing working code and configurations. Do not replace files without understanding their purpose.
- Make the smallest coherent change. One logical feature at a time.
- Avoid drive-by refactors and unrelated formatting churn.
- Use type hints in Python and explicit types in TypeScript. Avoid `any` unless justified.
- Naming:
  - Python: `snake_case` for functions/variables/modules; `PascalCase` for classes.
  - TypeScript: `camelCase` for variables/functions; `PascalCase` for components/types.
  - Database: `snake_case`, plural table names.
- No wildcard imports. Keep imports organized.
- Handle errors explicitly. Do not swallow exceptions or fail silently.
- Return meaningful error messages. Do not expose stack traces or secrets to users.
- Log server-side only; never log passwords, tokens, or private content.
- Write comments only where they explain intent or non-obvious behavior. Remove dead and commented-out code.
- Do not introduce a dependency without a clear reason and owner approval.
- Do not create additional documentation files unless they are required by the SRS or explicitly requested.

---

## 5. Backend Development Conventions

- FastAPI app entry point: `backend/app/main.py`.
- Organize routers under `backend/app/api/`; keep route handlers thin.
- Put business logic in `backend/app/services/`.
- Use dependency injection for database sessions.
- Use SQLAlchemy 2.0 typed models (`Mapped`, `mapped_column`).
- Use Pydantic v2 schemas for all request/response bodies:
  - `Create`, `Update`, and `Read` schemas per entity.
  - `ConfigDict(from_attributes=True)` for ORM-backed reads.
  - Validate required fields, enums, and non-empty titles.
- Configuration:
  - Load settings through `pydantic-settings`.
  - Read from environment variables / `.env`.
  - Never hardcode credentials or connection strings.
- Database access:
  - Confirmed: async SQLAlchemy 2.0 with psycopg 3 (`postgresql+psycopg://`).
  - Do not mix sync and async ORM styles.
- Authentication and ownership:
  - Hash passwords with Argon2id; never store or log plaintext passwords.
  - Use HttpOnly, SameSite session cookies. Never store session tokens in `localStorage`.
  - Every query filters by the authenticated `user_id`.
  - Return `401` for unauthenticated requests; do not reveal another account's resources.
  - Rate-limit login attempts.
  - Account deletion cascades only that account's own data.
- REST conventions:
  - Resource routes: `/projects`, `/tasks`, `/health`, `/health/db`.
  - Use `GET` for reads, `POST` for creation, `PATCH` for partial updates, `DELETE` for deletion.
  - Return appropriate status codes: `200`/`201`, `204`, `400`/`422`, `404`, `409` where relevant.
  - Use a consistent JSON error shape.
- Tasks:
  - `project_id` is **optional**. Standalone tasks are valid.
  - `POST /tasks` must support an optional `project_id`.
  - `GET /projects/{project_id}/tasks` may remain as a convenience route.
  - `parent_task_id` is optional and limited to **one level**. A subtask cannot have subtasks.
  - A subtask inherits its parent's project.
  - Do not auto-complete a parent when all subtasks are done; completion is manual.
  - When subtasks exist, ignore the parent's own estimate for planning and sum the children.
- Project deletion:
  - Confirmed policy: set associated tasks’ `project_id` to `NULL` so they become standalone (`ON DELETE SET NULL`); require UI confirmation.
  - Do not cascade-delete tasks by default.
  - Never delete unrelated data.
- Timestamps:
  - `created_at` and `updated_at` are server-managed UTC timestamps.
  - Task `completed_at` is set when status becomes `Completed` and cleared when reopened.
- Enums:
  - Project status: `Planned`, `Active`, `On Hold`, `Completed`, `Archived`.
  - Project priority: `Low`, `Medium`, `High`.
  - Task status: `Todo`, `In Progress`, `Completed`.
  - Task priority: `Low`, `Medium`, `High`.
- Daily plans:
  - Store one plan per account and date; past plans are read-only.
  - Snapshot task title and planned minutes in plan items.
  - Exactly one most important task (MIT) per plan.
  - Carry-forward creates new items in the next plan; it never mutates history.
- Focus sessions:
  - Store the task link, planned minutes, actual duration, and pauses.
  - Actual duration excludes paused time.
  - Persist at most one active session per account so refresh does not lose it.
  - Derive remaining and overtime seconds in the API serializer from planned minutes and elapsed focus; no extra schema column is needed.
- Ideas:
  - Only a title is required.
  - Promotion creates a project and links the idea to it.
- Export:
  - JSON bundle and per-entity CSV.
  - Include a schema version and export timestamp.
- Calendar:
  - ICS only. Stable event IDs, incrementing sequence, revocable feed token.
  - Never log the feed token.
- Notifications:
  - Free channels only: ntfy (default) or Telegram. No paid push services.
  - Deterministic triggers only; no vague or promotional notifications.
  - Deduplicate per account, event, and day; enforce quiet hours and a daily cap.
  - Protect the dispatch endpoint with a shared secret.
  - Never send task titles over a public topic.
  - Mock outbound calls in tests.
- Commitment guard:
  - Hard-block only new Active projects beyond the configured limit.
  - Soft-warn on workload; never block edits, completion, or deletion.
  - Momentum is opt-in: a day counts only when the MIT is done, a rest day is declared, or a freeze applies.
  - Show a private streak number when momentum is enabled. Never make it public, never pair it with a countdown, and use neutral wording when it restarts.
- CORS:
  - Allow only the local frontend origin during development.
  - Do not use wildcard CORS in production.
- M1 has no login interface, no AI endpoints, and no notification system. Data is user-scoped and uses a bootstrap account.

---

## 6. Frontend Development Conventions

- React function components and hooks. TypeScript + Vite.
- Structure:
  - `pages/` for route-level screens.
  - `components/` for reusable UI.
  - `services/api.ts` for the typed API client.
  - `types/` for shared TypeScript interfaces.
- API client:
  - Centralize fetch logic in one typed client.
  - Use `VITE_API_URL` for the backend base URL.
  - Handle loading, success, and error states.
  - Never put secrets in frontend code or `VITE_` variables.
- State:
  - Prefer local component state.
  - Do not add a state management library without justification and approval.
- UI:
  - Follow `DESIGN.md` for navigation, layout, typography, palette, spacing, and states.
  - Clean, modern, minimal, distraction-free.
  - Clear hierarchy, readable typography, consistent spacing, simple navigation.
  - Responsive across desktop and mobile.
  - Provide accessible labels and keyboard-friendly controls.
  - Provide meaningful empty, loading, and error states.
- Navigation:
  - Planned sections: Today, Projects, Tasks, Inbox, Daily Plan, Focus, Reflect, Calendar, Settings, Account.
  - Overview is a view of Today, not a separate navigation item.
  - Daily-plan history lives at `/plan/:date`; past plans are read-only.
  - AI is inline only. Do not add a general AI chat page.
  - In M1, implement Today, Projects, and Tasks.
  - Show unimplemented sections as “coming soon” or disabled. Do not present them as functional.
- Authentication:
  - Protect routes with a session check once authentication lands.
  - Redirect unauthenticated users to login; never cache private data across accounts.
- Focus timer:
  - Provide a small floating timer driven by the server-side active session so navigation does not lose it.
  - A planned countdown stops at `00:00` and switches to extra time while the session stays open; overtime is shown in the finish step, summary, and history.
  - The optional Electron wrapper (`desktop/`) loads the same-origin app and hosts `/focus-overlay` in an always-on-top window; both windows sync through the server session and `BroadcastChannel`.
  - Keep the desktop preload bridge minimal, never expose Node APIs to page content, and never store credentials in the wrapper.
- Forms:
  - Validate input and show clear messages.
  - Disable submit while a request is pending.
  - Confirm destructive actions such as deleting a project or task.
- Styling:
  - Follow the existing CSS conventions and `DESIGN.md`.
  - Typography: Fraunces for display, Inter for interface text; self-host and keep a fallback stack.
  - Palette: sage action color, apricot MIT highlight, warm neutral canvas.
  - Do not add a UI framework or CSS-in-JS library without approval.
- Package manager:
  - Use pnpm, matching the existing `pnpm-lock.yaml`.
  - Do not add npm or yarn lockfiles.
- The frontend communicates only with the FastAPI backend. It must never access the database or the AI model directly.

---

## 7. Database and Migration Conventions

- Target database: PostgreSQL. The SQLite prototype is legacy and must not be extended.
- Use Alembic for every schema change.
- Do not use `create_all()` at application runtime; schema changes belong in migrations.
- Keep migrations under version control.
- Naming:
  - Plural `snake_case` table names: `users`, `sessions`, `projects`, `tasks`, `ideas`, `daily_plans`, `daily_plan_items`, `focus_sessions`, `reflections`.
  - `snake_case` columns.
  - Foreign keys: `<singular_entity>_id` (e.g., `project_id`, `parent_task_id`).
  - Index foreign keys and columns used for filtering/sorting.
- Primary keys:
  - Preserve the existing convention: integer auto-increment `id`.
  - Do not change the primary-key strategy without approval and a migration.
- Timestamps:
  - `created_at` and `updated_at` on both entities, UTC.
  - `completed_at` on tasks, nullable.
- Enums:
  - Use the exact SRS values for project/task status and priority.
  - Enforce at the application layer and, where practical, with database constraints.
- Relationships:
  - Every user-owned table carries `user_id` and is queried within that account.
  - One project has many tasks.
  - `tasks.project_id` is nullable and uses `ON DELETE SET NULL`.
  - A task may have one parent and many subtasks, limited to one level; `parent_task_id` uses `ON DELETE CASCADE`.
  - One daily plan has many plan items; items snapshot task title and planned minutes.
  - Plan items reference tasks with `ON DELETE SET NULL` so history survives task deletion.
  - Focus sessions link to tasks; interruptions link to sessions.
  - Ideas may link to a promoted project.
- Constraints:
  - Titles are `NOT NULL` and validated as non-empty.
  - Status and priority must be valid values.
  - Do not add unrelated cascades.
- Migrations:
  - One logical schema change per revision.
  - Test both upgrade and downgrade.
  - Never edit a migration that has already been applied.
  - Keep seed/test data separate from schema migrations.
- M1 schema includes `users`, `sessions`, `projects`, and `tasks` only.
- Do not add later-milestone entities (daily plans, plan items, focus sessions, reflections, ideas, notification logs, AI proposals) during M1. Design for expansion, but do not implement them prematurely.

---

## 8. Testing and Verification

- Backend:
  - Use pytest + httpx.
  - Use an isolated test database or transaction rollback.
  - Cover success cases, validation errors (`422`), not-found (`404`), standalone tasks, and the project-deletion policy.
  - Cover one-level subtasks and parent progress.
  - Cover daily plans, MIT uniqueness, carry-forward, and history snapshots.
  - Cover authentication: `401`, session expiry, and cross-account isolation with two users.
  - Cover export shape and ICS generation.
  - Override the database dependency in tests; do not test against the dev database.
  - Mock Ollama and outbound notification calls; tests must not require a live model or network.
- Frontend:
  - Use Vitest + React Testing Library.
  - Test forms, task interactions, and the API client with mocked requests.
  - Avoid `any` in tests.
- Before claiming a feature is complete:
  - Run the relevant backend tests.
  - Run the frontend typecheck/build/lint/tests.
  - Perform a manual smoke test for UI changes.
  - Verify migrations upgrade and downgrade.
- Common commands (Windows PowerShell):
  - Backend: `cd backend; .\.venv\Scripts\Activate.ps1; uvicorn app.main:app --reload --port 8000`
  - Backend tests: `pytest -v`
  - Migrations: `alembic upgrade head`
  - Frontend: `cd frontend; pnpm dev`
  - Frontend checks: `pnpm build`, `pnpm lint`, `pnpm test` (once configured)
  - PostgreSQL: `docker compose -f infra/docker-compose.yml up -d`
- Report:
  - Files changed.
  - Implementation details.
  - Tests run and results.
  - Known limitations.
- Do not claim a feature is complete unless it has been verified.

---

## 9. Security and Environment Variables

- Keep configuration and credentials in environment variables.
- `.env` is local and gitignored. `.env.example` is committed with placeholders only.
- Expected variables (adjust if the implementation requires more, but document them):
  - `DATABASE_URL`
  - `POSTGRES_USER`
  - `POSTGRES_PASSWORD`
  - `POSTGRES_DB`
  - `POSTGRES_PORT`
  - `BACKEND_PORT`
  - `FRONTEND_PORT`
  - `VITE_API_URL`
  - `SESSION_SECRET`
  - `CALENDAR_FEED_SECRET`
  - `NOTIFICATION_DISPATCH_SECRET`
  - `NTFY_SERVER`, `NTFY_TOPIC`
  - `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` (optional alternative to ntfy)
- Only `VITE_`-prefixed variables are exposed to the frontend. Never put secrets there.
- Restrict CORS to the local frontend origin during development.
- Validate and sanitize input on the backend with Pydantic; validate on the frontend for user experience.
- Do not log sensitive information.
- Do not expose stack traces or internal details to end users.
- M1 uses a bootstrap account and has no login interface. Authentication is Milestone 3; do not add it earlier.
- Require HTTPS whenever the backend is reachable beyond localhost. Do not expose Uvicorn directly to the public internet.
- Use HttpOnly, SameSite session cookies and Argon2id hashing; never store sessions in `localStorage`.
- Treat calendar feed tokens and notification topics as secrets; they must be revocable and must never appear in logs or the frontend bundle.
- On free-tier deployments, enforce rate limits and quotas and document cold-start behavior.
- Public registration is open by default; add an invite code or admin approval if abuse becomes a problem.
- No paid services or external AI APIs. Local AI, when added in M6, stays behind the backend.
- The AI model must never receive unrestricted database access.

---

## 10. AI Integration Principles

**AI is Milestone 6 and is outside M1–M5.** Do not implement any AI functionality earlier.

When AI is implemented:
- Use Ollama + Llama 3.2 for local inference, as confirmed by the owner.
- Expose AI as inline contextual actions only. Do not add a general chat page.
- AI must never be required for a core workflow; every AI action needs a manual alternative.
- The frontend must never call Ollama directly.
- Add a backend AI service layer; the backend owns context retrieval, validation, and persistence.
- Give the model curated application context, not unrestricted database access.
- AI may propose actions, but it must not automatically change project or task data.
- The user must explicitly approve AI-proposed changes.
- The backend must validate all AI-generated structured outputs before applying them.
- Handle model errors, timeouts, and malformed responses gracefully.
- AI must acknowledge uncertainty, must not invent completion or progress, and must not shame the user.
- AI must not encourage unnecessary new projects.
- Do not use paid AI APIs or send private application data to external services without explicit consent.
- Keep AI code isolated so it can be added without destabilizing the M1 foundation.

---

## 11. Incremental Development Workflow

1. Read `requirements.md` and this file.
2. Inspect the repository and current state. Do not assume an empty project.
3. Choose one milestone deliverable or one logical feature.
4. Plan the smallest coherent change and list the files to touch.
5. Preserve working code. Do not delete or replace files without understanding them and, where required, owner approval.
6. Implement in dependency order: migration → model → schema → service → route → test → frontend.
7. Run the relevant tests and verification commands.
8. Report modified files, implementation details, test results, and known limitations.
9. Update documentation only when necessary.
10. Stop and ask when requirements are ambiguous, conflicting, or out of scope.

**Do not:**
- Claim a feature is complete without verification.
- Introduce unnecessary dependencies, files, or documentation.
- Recreate the retired `implementation_plan.md`.
- Mix multiple unrelated features in one change.
- Implement later-milestone features early.

---

## 12. Scope Control

- `requirements.md` is the product source of truth. Do not replace it.
- Do not invent requirements or add features that are not in the SRS.
- Technical conventions in this file are engineering defaults, not product requirements. If a convention conflicts with the SRS, the SRS wins.
- ATLAS is a portfolio project: it must stay deployable on free-tier infrastructure with multiple isolated accounts and HTTPS.
- M1 in scope:
  - Application structure and navigation.
  - Dashboard interface, presented as the Today view (simplified is acceptable).
  - Project CRUD.
  - Task CRUD.
  - Project-task relationships, including standalone tasks.
  - User-scoped schema with `users`, `sessions`, and ownership columns; a bootstrap account.
  - PostgreSQL integration.
  - FastAPI backend.
  - React frontend integration.
  - Database migrations.
  - Basic validation and error handling.
  - Automated tests and setup documentation.
- M1 out of scope:
  - Login and registration interfaces (Milestone 3).
  - Daily planning, subtasks, focus sessions, reflections, momentum, export, calendar, notifications, and AI (later milestones).
  - Shared workspaces, roles, and collaboration.
  - Cloud synchronization.
  - Paid AI APIs.
  - Microservices.
  - Complex AI agent frameworks.
  - Autonomous AI database modification.
  - Automatic task scheduling.
  - Social features and team collaboration.
  - Excessive gamification. Bounded, opt-in momentum is in scope; public streaks and leaderboards are not.
  - Paid notification services. Free channels are in scope.
  - Mobile native applications.
  - Two-way calendar synchronization.
  - Nested subtasks beyond one level.
- If a requested change is out of scope, flag it and ask before implementing.
- Preserve the legacy Streamlit prototype as reference. Do not extend it. Do not delete it without explicit approval.
- Document any approved deviation from the SRS or this file.

---

**End of instructions.**
