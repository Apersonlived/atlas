# ATLAS Implementation Roadmap

**Status:** Approved — owner-confirmed 2026-12-05 (see §5).  
**Product source of truth:** `requirements.md` (ATLAS SRS, v1.0 Initial Draft).  
**Engineering conventions:** `AGENTS.md`.  
**Scope:** Single developer, Windows, incremental delivery, modular monolith.  
**Non-goals:** Microservices, premature agent orchestration, multi-user authentication in the initial milestones, paid services, mobile native apps.

> This roadmap is a planning document. It does not approve new product requirements. Where this roadmap and `requirements.md` disagree, `requirements.md` wins.
>
> The engineering decisions in §5 were approved by the owner on 2026-12-05. Changing any of them requires an explicit owner decision and an update to this file.

---

## 1. Requirements Alignment

The SRS already defines five milestones. This roadmap uses those as the committed backbone and maps the owner's candidate milestones into them.

| Roadmap milestone | SRS coverage | Status |
|---|---|---|
| M1 — Application Foundation | SRS Milestone 1 | Confirmed |
| M2 — Daily Planning and Prioritization | SRS Milestone 2 | Confirmed |
| M3 — Focus and Accountability | SRS Milestone 3 | Confirmed; delivered in phases 3A and 3B |
| M4 — Local AI Integration and AI-Assisted Planning | SRS Milestone 4 | Confirmed; delivered in phases 4A and 4B |
| M5 — Refinement and Reliability | SRS Milestone 5 | Confirmed |

### Candidate milestones compared with the SRS

| Candidate | SRS comparison | Roadmap treatment |
|---|---|---|
| Improved project and task management | The SRS includes project/task fields, filters, sorting, overdue identification, progress tracking, and a deletion policy. M1 delivers core CRUD and dashboard highlights. Advanced management is not a separate SRS milestone. | Candidate backlog. Requires approval before becoming a milestone. Some items may be folded into M2 or M5. |
| Daily planning and prioritization | SRS Milestone 2. | Committed as M2. |
| Focus sessions | SRS Milestone 3 includes a focus workspace and session tracking. | Committed as M3, phase 3A. |
| Accountability and reflection | SRS Milestone 3 includes daily reflection and weekly progress. | Committed as M3, phase 3B. |
| AI-assisted task breakdown and planning | SRS Milestone 4 includes task breakdown, planning recommendations, and a confirmation workflow. | Committed as M4, phase 4B. |
| Local AI integration using Ollama | SRS Milestone 4 includes Ollama and an AI service layer. | Committed as M4, phase 4A. |
| AI-powered progress analysis | SRS M3 includes basic productivity insights; the SRS future considerations mention pattern analysis and workload recommendations. Full AI-powered analysis is not an approved M4 deliverable. | Candidate backlog. Requires approval; likely after M4. |

**Important:** Candidate backlog items are not approved requirements. Do not implement them without explicit owner approval and a documented SRS update if they become committed.

---

## 2. Roadmap at a Glance

| Milestone | Goal | Primary outcome | Depends on |
|---|---|---|---|
| M1 | Application Foundation | A working React + FastAPI + PostgreSQL app with project/task CRUD, dashboard, navigation, migrations, tests, and setup docs | Requirements and AGENTS.md |
| M2 | Daily Planning and Prioritization | A daily plan with selected tasks, priorities, workload view, and carry-forward | M1 |
| M3 | Focus and Accountability | Focus sessions, reflection, and basic progress insight | M1; M2 helpful |
| M4 | Local AI Integration and AI-Assisted Planning | Local Ollama-assisted proposals with user approval and backend validation | M1–M3; Ollama installed |
| M5 | Refinement and Reliability | A polished, reliable, well-tested application with complete documentation | M1–M4 |

**Delivery rule:** Complete and verify one milestone before starting the next. For a solo developer, sequential delivery is safer than parallel milestone work.

---

## 3. Cross-Milestone Principles

- **Vertical slices:** For each feature, implement database → backend → API → frontend → tests.
- **One logical feature at a time:** Keep changes reviewable and reversible.
- **No big-bang rewrite:** Build the new stack alongside the legacy prototype. Do not delete the prototype without explicit approval.
- **Git discipline:** Commit after each verified task. Do not leave large uncommitted changes.
- **Tests before “done”:** A feature is not complete until its relevant tests and manual checks pass.
- **Documentation only when required:** Keep the root README and setup instructions current. Do not create extra documentation files.
- **No microservices:** One FastAPI backend, one React frontend, one PostgreSQL database.
- **No premature agent orchestration:** AI is a later milestone and must not shape M1 architecture beyond a clean service boundary.
- **Local-first AI:** Ollama and Llama 3.2 are future M4 components. No paid AI APIs.
- **Scope control:** If a request is not in the SRS, flag it and ask before implementing.

### Confirmed technical decisions

Owner-confirmed on 2026-12-05. These are engineering conventions from `AGENTS.md`, not new product requirements:

- Frontend: React + TypeScript + Vite, using the existing pnpm toolchain.
- Backend: Python + FastAPI + Pydantic v2.
- Database: PostgreSQL + SQLAlchemy 2.0 + Alembic + psycopg 3.
- DB style: async SQLAlchemy with psycopg 3 (`postgresql+psycopg://`). Do not mix sync and async.
- Local ports: backend `8000`, frontend `5173`, PostgreSQL `5432`.
- PostgreSQL runs in Docker Compose; FastAPI and React run locally.
- Project deletion policy: `ON DELETE SET NULL` for `tasks.project_id` (tasks become standalone), with UI confirmation.
- M2 task breakdown: manual breakdown into smaller standalone tasks. No subtask model without separate approval.
- Testing: pytest + httpx for backend; Vitest + React Testing Library for frontend.

---

# Milestone 1 — Application Foundation

## Goal

Build a functional application foundation: a React application shell with navigation and a simplified dashboard, a FastAPI backend, PostgreSQL persistence, project and task CRUD, Alembic migrations, basic validation and error handling, automated tests, and setup documentation.

**M1 completion criterion (SRS):** A user can create, view, update, and delete projects and tasks through the frontend, with changes persisted in PostgreSQL.

## Features

- Responsive application shell and navigation.
- M1 navigation: Dashboard, Projects, Tasks.
- Unimplemented sections (Daily Plan, Focus, Reflections, AI Assistant, Settings) shown as “coming soon” or disabled, not as functional pages.
- Simplified dashboard:
  - Active projects.
  - Tasks requiring attention, including overdue tasks.
  - Recently updated projects.
  - Task completion progress.
  - Quick actions to create a project or task.
- Project CRUD:
  - Title, description, status, priority, start date, target date.
  - Created and updated timestamps.
  - Status values: Planned, Active, On Hold, Completed, Archived.
  - Priority values: Low, Medium, High.
- Task CRUD:
  - Title, description, optional project, status, priority, due date, estimated duration.
  - Created, updated, and completed timestamps.
  - Status values: Todo, In Progress, Completed.
  - Priority values: Low, Medium, High.
  - Standalone tasks are supported.
- Project-task relationship:
  - One project has many tasks.
  - A task may belong to one project or exist independently.
- Project detail view with its tasks.
- Global tasks view, including standalone tasks.
- Basic validation and meaningful error handling.
- Health endpoints for the API and database.
- Setup documentation and automated API tests.

**Explicitly not in M1:** AI, Ollama, authentication, multi-user support, notifications, daily planning, focus sessions, reflections, advanced analytics, bulk actions, and a subtask model.

## Technical Components

**Frontend**
- React + TypeScript + Vite.
- Router and layout shell.
- Pages: Dashboard, Projects, Project Detail, Tasks.
- Components: ProjectForm, TaskForm, TaskItem, EmptyState, ErrorState, navigation.
- Typed API client in `frontend/src/services/api.ts`.
- Shared types in `frontend/src/types/`.
- Responsive CSS following existing conventions.

**Backend**
- FastAPI app entry point in `backend/app/main.py`.
- Pydantic Settings configuration in `backend/app/core/config.py`.
- SQLAlchemy 2.0 session and declarative base.
- Models: Project, Task.
- Pydantic v2 schemas: Create, Update, Read.
- Routers for projects, tasks, and health.
- Service layer for business logic and validation.
- CORS restricted to the local frontend origin.

**Database**
- PostgreSQL via Docker Compose.
- Initial Alembic migration for `projects` and `tasks`.
- Foreign key from `tasks.project_id` to `projects.id`, nullable.
- Indexes on foreign keys and common filters.

**Infrastructure and configuration**
- `infra/docker-compose.yml` for PostgreSQL with a named volume and healthcheck.
- `.env.example` with documented variables.
- `backend/requirements.txt` pinned to the installed environment.
- Root `README.md` with setup and run instructions.
- Git repository with a baseline commit.

**Testing**
- pytest + httpx for API tests.
- Vitest + React Testing Library for frontend tests.

## Dependencies

- Approved `requirements.md` and `AGENTS.md`.
- Owner confirmation of:
  - Confirmed DB style: async with psycopg 3.
  - Confirmed project deletion policy: `ON DELETE SET NULL` with confirmation.
  - Local ports.
  - Package manager (existing pnpm).
- Git repository initialized.
- Docker Desktop available.
- Python virtual environment available.
- Node.js and pnpm available.
- No AI or authentication dependencies.

## Tasks in Implementation Order

1. **Confirm M1 decisions and create the safety baseline.**
   - Confirm async/sync, ports, deletion policy, and package manager.
   - Initialize Git and commit the current repository as-is.
   - Add root `README.md`, `.env.example`, and `backend/requirements.txt`.
   - Update `.gitignore` only if a required artifact is not already ignored.

2. **Create the backend skeleton.**
   - Add `backend/app/` package structure.
   - Add settings, database session, declarative base, and app factory.
   - Add `GET /health`.

3. **Add PostgreSQL infrastructure.**
   - Add `infra/docker-compose.yml`.
   - Add PostgreSQL healthcheck and named volume.
   - Add `GET /health/db` and verify connectivity.

4. **Define models and the initial migration.**
   - Add Project and Task models using the SRS fields and enums.
   - Make `tasks.project_id` nullable.
   - Add timestamps and `completed_at`.
   - Create the Alembic configuration and initial migration.
   - Verify `alembic upgrade head` and `alembic downgrade base`.

5. **Add Pydantic v2 schemas.**
   - ProjectCreate, ProjectUpdate, ProjectRead.
   - TaskCreate, TaskUpdate, TaskRead.
   - Validate non-empty titles, enums, dates, and optional fields.

6. **Implement Project CRUD API.**
   - List, create, read, update, and delete projects.
   - Implement the confirmed project deletion policy.
   - Add 404 and 422 handling.

7. **Implement Task CRUD API.**
   - List all tasks, including standalone tasks.
   - Create tasks with optional `project_id`.
   - Read, update, and delete tasks.
   - Provide a project-scoped task list as a convenience route.
   - Set and clear `completed_at` on status transitions.

8. **Add backend tests.**
   - Project CRUD success and not-found cases.
   - Task CRUD success, standalone-task, and not-found cases.
   - Validation errors.
   - Project deletion policy.
   - Health endpoints.
   - Migration upgrade/downgrade against an isolated test database.

9. **Build the frontend shell and navigation.**
   - Router and layout.
   - Dashboard, Projects, and Tasks navigation.
   - Disabled/coming-soon treatment for later modules.
   - Responsive layout.

10. **Add the typed frontend API client and types.**
    - Base URL from `VITE_API_URL`.
    - Typed project and task operations.
    - Consistent error handling.

11. **Build the simplified dashboard.**
    - Active projects.
    - Tasks requiring attention and overdue tasks.
    - Recently updated projects.
    - Completion progress.
    - Quick create actions.

12. **Build the Projects UI.**
    - Project list, create, edit, delete.
    - Project detail with associated tasks.
    - Destructive-action confirmation.

13. **Build the Tasks UI.**
    - Global task list, including standalone tasks.
    - Create, edit, delete, and status changes.
    - Optional project assignment.
    - Due date and priority display.

14. **Wire frontend and backend.**
    - CORS for the frontend origin.
    - Loading, empty, and error states.
    - Form validation messages.
    - Verify persistence after refresh.

15. **Add frontend tests.**
    - Form submission and validation.
    - Task item interactions.
    - API client behavior with mocked requests.

16. **Complete documentation and end-to-end verification.**
    - Root README setup steps.
    - Backend/test/migration commands.
    - Docker Compose instructions.
    - Manual CRUD walkthrough.
    - Verify from a clean shell.

## Acceptance Criteria

M1 is accepted when all SRS M1 acceptance criteria are met:

1. Frontend starts successfully.
2. FastAPI backend starts successfully.
3. PostgreSQL runs through Docker Compose.
4. Backend connects to PostgreSQL.
5. Database migrations execute successfully.
6. Projects can be created, viewed, updated, and deleted.
7. Tasks can be created, viewed, updated, and deleted.
8. Tasks can be associated with projects.
9. Frontend changes persist in the database.
10. Invalid input is handled correctly.
11. API endpoints have appropriate tests.
12. The application can be set up using documented instructions.
13. No mandatory paid service is required.

Additional M1 checks:

- Standalone tasks can be created and viewed without a project.
- Project deletion follows the confirmed policy and does not delete unrelated data.
- Dashboard shows active projects, attention tasks, recent projects, and progress.
- Unimplemented navigation items are clearly marked as coming soon or disabled.
- The layout is usable on desktop and mobile screen sizes.
- No AI, authentication, or notification code is present.

## Testing Strategy

**Backend**
- pytest + httpx with an isolated test database.
- Cover project and task CRUD success paths.
- Cover 404 and 422 cases.
- Cover standalone tasks.
- Cover the project deletion policy.
- Cover `/health` and `/health/db`.
- Verify Alembic upgrade and downgrade.

**Frontend**
- Vitest + React Testing Library.
- Test form validation and submission.
- Test task status interactions.
- Test the API client with mocked requests.
- Run TypeScript build and lint.

**Manual end-to-end**
- Start PostgreSQL with Docker Compose.
- Run migrations.
- Start the backend and frontend.
- Create, edit, complete, and delete projects and tasks.
- Refresh the browser and verify persistence.
- Check responsive layout at desktop and mobile widths.

## Definition of Done

- All M1 acceptance criteria pass.
- Backend and frontend tests pass.
- TypeScript build and lint pass.
- Alembic upgrade and downgrade work.
- The app runs from documented setup instructions.
- No secrets are committed.
- No known blocker remains.
- Changes are committed to Git.
- The legacy prototype remains untouched.

---

# Milestone 2 — Daily Planning and Prioritization

## Goal

Help the user decide what to work on each day by selecting tasks, identifying the most important task, setting a realistic workload, and carrying incomplete work forward.

## Features

- Daily Plan page for a selected date.
- Select tasks for the day from existing tasks.
- Mark one task as the most important.
- View total planned workload and estimated duration.
- Carry forward incomplete tasks from previous days.
- Adjust the plan when circumstances change.
- Dashboard “Today’s priorities” section.
- Manual task breakdown into smaller tasks.
- No AI recommendations in M2; AI-assisted planning belongs to M4.

**Confirmed decision (2026-12-05):** Task breakdown in M2 means the user manually creates smaller standalone tasks. Do not introduce a subtask model. Adding one later requires separate approval and an SRS update.

## Technical Components

**Backend**
- New models for daily plans and planned tasks, or an approved alternative such as a planned-date field on tasks.
- Alembic migration.
- Pydantic schemas for daily plans and plan items.
- Services for planning, prioritization, workload calculation, and carry-forward.
- REST endpoints for creating, reading, updating, and carrying forward a daily plan.

**Frontend**
- Daily Plan page.
- Task selection and prioritization controls.
- Workload summary.
- Carry-forward action.
- Dashboard integration for today’s priorities.
- Responsive layout and empty states.

**Data**
- Preserve task history when plans change.
- Do not duplicate task records unnecessarily.
- Ensure carry-forward does not silently create duplicate plan entries.

## Dependencies

- M1 complete and verified.
- Stable project/task models and APIs.
- Confirmed task-breakdown approach.
- Confirmed daily-plan data model.

## Tasks in Implementation Order

1. Confirm the daily-plan data model and the task-breakdown approach.
2. Add the migration for the approved plan model.
3. Add backend schemas and validation.
4. Implement plan creation, selection, prioritization, and update services.
5. Implement carry-forward logic for incomplete tasks.
6. Add daily-plan API endpoints.
7. Build the Daily Plan page.
8. Add workload and priority display.
9. Integrate today’s priorities into the dashboard.
10. Implement the approved manual task-breakdown flow.
11. Add backend and frontend tests.
12. Update documentation.

## Acceptance Criteria

- A user can create or open a plan for a date.
- Tasks can be added to and removed from the plan.
- One task can be marked as the most important.
- The plan shows a realistic workload summary.
- Incomplete tasks can be carried forward without duplicates.
- The plan can be adjusted and persisted.
- Today’s priorities appear on the dashboard.
- The approved task-breakdown flow works.
- Invalid input is handled with clear messages.
- The page is responsive.

## Testing Strategy

- Backend tests for plan creation, task selection, prioritization, workload calculation, carry-forward, and validation.
- Frontend tests for selection, prioritization, and carry-forward interactions.
- Manual test across two consecutive dates to verify carry-forward.
- Regression test M1 project/task flows.

## Definition of Done

- All M2 acceptance criteria pass.
- Daily-plan tests pass.
- No duplicate tasks or plan entries after carry-forward.
- Dashboard integration is verified.
- Documentation is updated.
- Changes are committed to Git.

---

# Milestone 3 — Focus and Accountability

## Goal

Help the user work consistently and reflect constructively on progress, without punishment or excessive gamification.

This milestone is delivered in two phases because the SRS groups focus and accountability together, while they are independently useful:

- **3A — Focus Workspace and Sessions**
- **3B — Accountability and Reflection**

## Features

**3A — Focus**
- Select a task to focus on.
- Display the current task and description.
- Start, pause, resume, and finish a focus session.
- Record session duration.
- Record interruptions or distractions.
- Show a simple session summary.
- No fixed Pomodoro schedule.

**3B — Accountability**
- Daily reflection.
- Record completed work.
- Record blockers and difficulties.
- Record distractions or reasons for delays.
- Review unfinished tasks.
- Weekly progress view.
- Identify recurring obstacles.
- Basic productivity insights.
- Constructive, non-judgmental tone.

**Not in M3:** AI-generated reflections, AI coaching, notifications, gamification.

## Technical Components

**Backend**
- FocusSession model and migration.
- DailyReflection model and migration.
- Pydantic schemas and services.
- Focus-session lifecycle endpoints.
- Reflection endpoints.
- Weekly progress aggregation.
- Server-side validation of durations and timestamps.

**Frontend**
- Focus page with task selection and timer controls.
- Session summary and interruption capture.
- Reflections page with daily form and weekly view.
- Dashboard integration for current focus or recent reflection.
- Responsive layout and clear empty states.

## Dependencies

- M1 complete.
- M2 helpful for selecting today’s tasks, but not strictly required.
- Confirmed fields and flows for focus sessions and reflections.

## Tasks in Implementation Order

1. Confirm focus-session and reflection fields, flows, and time-handling rules.
2. Add migrations for focus sessions and daily reflections.
3. Add backend schemas and validation.
4. Implement the focus-session lifecycle service and endpoints.
5. Add interruption recording.
6. Build the Focus page and timer UI.
7. Implement reflection services and endpoints.
8. Build the Reflections page.
9. Add weekly progress and basic insight queries.
10. Integrate focus and reflection summaries into the dashboard.
11. Add backend and frontend tests.
12. Update documentation.

## Acceptance Criteria

- A user can start, pause, resume, and finish a focus session.
- Session duration is recorded accurately.
- Interruptions can be recorded.
- A session summary is shown.
- A daily reflection can capture completed work, blockers, distractions, and unfinished tasks.
- Weekly progress and recurring obstacles are visible.
- The tone is constructive and non-punitive.
- Data persists correctly.
- The UI is responsive.
- No AI or notification features are included.

## Testing Strategy

- Backend tests for session lifecycle, pause/resume timing, interruption recording, reflection CRUD, and weekly aggregation.
- Frontend tests for timer controls, session summary, and reflection form.
- Manual test of a full focus session and reflection cycle.
- Regression test M1 and M2 flows.

## Definition of Done

- All M3 acceptance criteria pass.
- Focus and reflection tests pass.
- Weekly progress is verified with sample data.
- No fixed Pomodoro behavior is imposed.
- Documentation is updated.
- Changes are committed to Git.

---

# Milestone 4 — Local AI Integration and AI-Assisted Planning

## Goal

Introduce contextual, local AI assistance through Ollama, with the backend as the only AI gateway, user approval for all proposed changes, and strict validation of AI outputs.

This milestone is delivered in two phases:

- **4A — Local AI Foundation**
- **4B — AI-Assisted Task Breakdown and Planning**

**AI-powered progress analysis is not part of this committed milestone.** It remains a candidate backlog item.

## Features

**4A — Foundation**
- Ollama integration using Llama 3.2.
- Backend AI service layer.
- Context retrieval from projects, tasks, priorities, deadlines, daily plans, reflections, and focus summaries.
- Structured output schemas and validation.
- AI error, timeout, and malformed-response handling.
- Proposal infrastructure that does not modify data automatically.

**4B — Assistance**
- Natural-language task creation proposals.
- Task breakdown and clarification.
- Daily planning recommendations.
- Priority suggestions.
- Project progress summaries.
- Reflection assistance.
- Identification of competing project commitments.
- Suggestions for managing distractions and new project ideas.
- User confirmation workflow:
  - AI proposes.
  - User reviews.
  - User approves or rejects.
  - Backend validates and persists only approved changes.

**AI constraints:**
- Local inference only.
- No paid AI APIs.
- Frontend never calls Ollama directly.
- AI never receives unrestricted database access.
- AI must not invent completion or progress.
- AI must not shame the user.
- AI must not encourage unnecessary new projects.

## Technical Components

**Backend**
- AI service module and Ollama client.
- Configuration for Ollama base URL, model name, and timeout.
- Context retrieval service.
- Pydantic schemas for AI proposals and structured outputs.
- Validation layer for AI responses.
- Proposal endpoints for task creation, breakdown, planning, priority, progress, and reflection.
- Audit-safe persistence that applies only approved proposals.

**Frontend**
- AI Assistant page.
- Context-aware prompt entry.
- Proposal review UI.
- Approve/reject controls.
- Loading, timeout, and error states.
- Clear indication that AI output is a proposal, not an automatic change.

**Testing**
- Mocked Ollama client for automated tests.
- No live model dependency in CI.
- Manual local test with Ollama and Llama 3.2.

## Dependencies

- M1–M3 complete and verified.
- Ollama installed locally.
- Llama 3.2 model pulled and available.
- Confirmed hardware/performance expectations.
- Stable project, task, plan, focus, and reflection APIs.
- No paid AI service.

## Tasks in Implementation Order

1. Confirm Ollama setup, model name, base URL, timeout, and local hardware expectations.
2. Add AI configuration and an Ollama client wrapper.
3. Add an AI service layer and health check.
4. Implement context retrieval from existing application data.
5. Define structured output schemas for proposals.
6. Implement response validation and error handling.
7. Add proposal endpoints for task creation and task breakdown.
8. Add proposal endpoints for daily planning and priority suggestions.
9. Add proposal endpoints for progress summaries and reflection assistance.
10. Add competing-commitment and distraction suggestions.
11. Build the AI Assistant page and proposal review UI.
12. Implement approve/reject and backend application of approved changes.
13. Add mocked AI tests and validation tests.
14. Perform a manual local Ollama test.
15. Update documentation with Ollama setup and limitations.

## Acceptance Criteria

- AI responses use relevant application context.
- AI produces proposals only; no automatic data changes.
- The user can approve or reject every proposed change.
- Approved changes are validated by the backend before persistence.
- Malformed, timed-out, or failed AI responses are handled gracefully.
- The frontend never calls Ollama directly.
- AI has no unrestricted database access.
- No paid AI API is used.
- AI does not invent completion/progress, shame the user, or encourage unnecessary projects.
- Automated tests do not require a live model.
- A manual local Ollama test succeeds.

## Testing Strategy

- Unit tests with a mocked Ollama client.
- Validation tests for malformed and partial structured outputs.
- Context-retrieval tests with representative project/task data.
- Approval-workflow tests: proposal, approve, persist; proposal, reject, no change.
- Manual local test with Ollama + Llama 3.2.
- Regression test M1–M3 flows.

## Definition of Done

- All M4 acceptance criteria pass.
- Mocked AI tests pass.
- Manual Ollama test is documented.
- No automatic AI data mutation exists.
- No paid service is required.
- AI limitations and setup are documented.
- Changes are committed to Git.

---

# Milestone 5 — Refinement and Reliability

## Goal

Improve usability, reliability, performance, and documentation after the core product milestones are complete.

## Features

- UI refinements based on real use.
- Performance improvements and appropriate indexes.
- Additional automated tests.
- Better error handling and recovery.
- Data backup and recovery considerations.
- Documentation updates.
- Accessibility and responsive improvements.
- Final application review.

## Technical Components

- No new architecture.
- Targeted database indexes.
- Error boundaries and improved API error responses.
- Backup/recovery notes or scripts.
- Test coverage improvements.
- Documentation updates.

## Dependencies

- M1–M4 complete and verified.
- A list of observed issues and priorities.

## Tasks in Implementation Order

1. Collect issues, limitations, and user feedback from M1–M4.
2. Prioritize fixes by user impact and risk.
3. Implement UI and UX refinements.
4. Add performance indexes and query improvements.
5. Add error handling and recovery improvements.
6. Add missing tests and regression coverage.
7. Document backup and recovery.
8. Update setup and usage documentation.
9. Perform a final end-to-end review.
10. Commit the final verified state.

## Acceptance Criteria

- No critical or high-severity known bugs remain.
- Core flows work reliably.
- Tests pass.
- Setup documentation is accurate.
- Backup/recovery is documented.
- Performance is acceptable for personal use.
- Accessibility and responsive behavior are verified.
- No paid service is required.

## Testing Strategy

- Full regression suite.
- Manual end-to-end review.
- Performance smoke test with representative data.
- Accessibility and responsive checks.
- Backup/recovery verification.

## Definition of Done

- All M5 acceptance criteria pass.
- Regression tests pass.
- Documentation is complete.
- No known blocker remains.
- Changes are committed to Git.

---

## 4. Candidate Backlog (Not Approved)

These items are candidates only. They must not be implemented without explicit owner approval and, where they change product scope, a documented update to `requirements.md`.

| Candidate | SRS comparison | Notes |
|---|---|---|
| Improved project and task management | The SRS lists filters, sorting, overdue identification, progress tracking, and a deletion policy. M1 delivers core CRUD and dashboard highlights. Advanced management is not a separate SRS milestone. | Could be folded into M2 or M5. Possible items: advanced filters, sorting, overdue views, bulk actions, archiving, project progress analytics, subtasks. |
| AI-powered progress analysis | SRS M3 includes basic productivity insights; SRS future considerations mention pattern analysis and workload recommendations. Not an approved M4 deliverable. | Candidate after M4. Requires approval. |
| Calendar integration | SRS future considerations. | Candidate. Requires approval. |
| Optional reminders | SRS future considerations; complex notifications are out of scope. | Candidate. Keep simple if approved. |
| Export and backup functionality | SRS future considerations; M5 includes backup/recovery considerations. | Candidate; may be partially addressed in M5. |
| Advanced local AI capabilities | SRS future considerations. | Candidate after M4. |
| Multi-user authentication | Explicitly out of scope for the initial development. | Do not implement without approval and an SRS update. |
| Cloud synchronization | Explicitly out of scope. | Do not implement. |
| Microservices / agent orchestration | Explicitly out of scope. | Do not implement. |
| Mobile native application | Explicitly out of scope. | Do not implement. |

---

## 5. Key Risks and Decisions

| Item | Risk | Decision (approved 2026-12-05) |
|---|---|---|
| Async vs sync SQLAlchemy | Affects session management, routes, and tests. Mixing styles causes bugs. | **Async** with psycopg 3. Applied consistently across models, services, routes, and tests. |
| Project deletion policy | Deleting a project could orphan or destroy tasks unexpectedly. | **`ON DELETE SET NULL`**: tasks become standalone. UI requires confirmation. |
| Task breakdown in M2 | The SRS lists task breakdown but also lists Task Subtasks as a future entity. | **Smaller standalone tasks** created manually. No subtask model without separate approval. |
| Candidate backlog scope creep | “Improved management” and “AI-powered analysis” could expand indefinitely. | Backlog stays **unapproved**. Prioritize explicitly; timebox any approved work. |
| Python 3.14 compatibility | Some libraries may lag behind Python 3.14. | Pin dependencies and run tests early in M1. |
| Ollama hardware/performance | Local inference may be slow or unavailable on some machines. | Document requirements, handle timeouts, and test with the actual local model. |
| Package manager mismatch | The SRS says npm; the repository uses pnpm. | **pnpm** is the confirmed package manager. No npm/yarn lockfiles. |
| Legacy prototype confusion | The ANCHOR Streamlit prototype could be mistaken for the target architecture. | Keep it as reference only; do not extend it; do not delete it without approval. |

---

## 6. Approval Checklist

Approved by the owner on 2026-12-05:

- [x] Confirm M1 scope and the recommended engineering defaults.
- [x] Confirm async vs sync SQLAlchemy — async with psycopg 3.
- [x] Confirm the project deletion policy — `ON DELETE SET NULL`.
- [x] Confirm the task-breakdown approach for M2 — smaller standalone tasks; no subtask model.
- [x] Confirm pnpm as the frontend package manager.
- [x] Confirm that candidate backlog items are not approved.
- [x] Confirm the milestone sequence M1 → M2 → M3 → M4 → M5.
- [x] Confirm the roadmap location — repository root `ROADMAP.md`.
