# ATLAS

ATLAS is a multi-account personal productivity, focus, and accountability web
application with isolated workspaces. It helps you define goals, organize them
into projects, break the work into tasks, decide what to do next, and review
your progress without punishment or unnecessary complexity.

## Project status

Milestone 1 (Application Foundation) is in progress. The React and Python
toolchains are scaffolded, but the API, database schema, and application UI are
not implemented yet. Do not expect a working app.

The approved scope (v1.3) is a multi-account application with isolated personal
workspaces, daily planning, optional one-level subtasks, focus sessions, data
export, ICS calendar export, free mobile notifications, and inline AI
assistance. Authentication is implemented in Milestone 3; Milestone 1 uses a
bootstrap account. The deployment target is a free-tier public portfolio demo.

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
  backend/            # FastAPI app (app/, alembic/, tests/) — in progress
  frontend/           # React + Vite app
  infra/              # docker-compose.yml for PostgreSQL — added in M1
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

### 3. Frontend

```powershell
cd frontend
pnpm install
pnpm dev
```

### 4. PostgreSQL

```powershell
docker compose -f infra/docker-compose.yml up -d
```

`infra/docker-compose.yml` is added during Milestone 1.

## Planned commands

These become available as Milestone 1 lands:

| Task | Command |
|---|---|
| Run the backend | `cd backend; .\.venv\Scripts\Activate.ps1; uvicorn app.main:app --reload --port 8000` |
| Backend tests | `cd backend; .\.venv\Scripts\Activate.ps1; pytest -v` |
| Migrations | `cd backend; .\.venv\Scripts\Activate.ps1; alembic upgrade head` |
| Run the frontend | `cd frontend; pnpm dev` |
| Frontend checks | `cd frontend; pnpm build; pnpm lint; pnpm test` |

## Not yet available

- API routes (`/projects`, `/tasks`, `/health`), migrations, and the dashboard.
- Project and task CRUD in the UI.
- Login and registration (Milestone 3).
- Daily planning, subtasks, focus sessions, reflections, momentum, export,
  calendar, notifications, and AI assistance (later milestones).

## Verification

A change is not complete until the relevant backend tests, frontend
build/lint/tests, and a manual smoke test pass. See `AGENTS.md` §8.
