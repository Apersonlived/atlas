# ATLAS – Software Requirements Specification (SRS)

**Project Name:** ATLAS  
**Document Type:** Software Requirements Specification  
**Version:** 1.3 – Experience Decisions  
**Revision Date:** 2026-12-14  
**Project Type:** Multi-account Personal Productivity and AI-Assisted Focus Management Web Application  
**Development Approach:** Incremental, milestone-based development  
**Primary User:** Individual user; multi-account deployment with isolated personal workspaces

> **Revision note (v1.3):** Owner-approved experience decisions from 2026-12-14. The Dashboard and Daily Plan are merged into a single "Today" landing view with a separate "Overview" summary view. Daily-plan history remains available per date. A visible, private momentum streak number is permitted alongside the freeze bank. Sage is the action color, apricot marks the MIT, and "Reflect" is the navigation label. Typography is Fraunces for display and Inter for interface text. See §14 Revision History.

---

# 1. Project Overview

## 1.1 Purpose

ATLAS is a personal productivity, focus, and accountability web application designed to help individuals manage projects, organize tasks, maintain consistency, and make meaningful progress toward their goals.

The application aims to address common productivity challenges such as:

- Difficulty deciding what to work on next.
- Starting multiple projects without completing existing ones.
- Breaking large goals into manageable tasks.
- Losing focus due to distractions or competing ideas.
- Struggling to maintain consistency.
- Having difficulty evaluating daily progress.
- Feeling overwhelmed by large workloads or unclear priorities.

ATLAS combines traditional productivity management with bounded, contextual AI assistance to help users plan work, identify priorities, reflect on progress, and remain accountable.

It should function as a practical personal working system rather than simply another task management application or conversational AI chatbot.

## 1.2 Vision

The vision of ATLAS is to provide a structured environment where users can:

1. Define what they want to accomplish.
2. Organize their goals into projects.
3. Break projects into achievable tasks.
4. Identify their most important next action.
5. Work with fewer distractions.
6. Review their progress and identify obstacles.
7. Make informed adjustments to their plans.
8. Build sustainable working habits over time.

ATLAS should prioritize consistency and meaningful progress over productivity metrics, excessive notifications, or gamification.

## 1.3 Target Users

ATLAS supports multiple accounts, each with an isolated personal workspace.

Each account is intended for an individual who:

- Manages multiple personal or professional projects.
- Is learning new skills or developing a career.
- Works independently on projects.
- Has difficulty maintaining focus and consistency.
- Wants structured guidance without rigid productivity rules.

Data isolation is mandatory: an account must never read or modify another account's data.

ATLAS is also a portfolio project. It must be deployable on free-tier infrastructure with multiple isolated accounts, HTTPS, and no mandatory paid service. The deployment target is a public demo, not only a private localhost tool.

Shared workspaces, collaboration, roles, and team features remain outside the current scope.

## 1.4 Product Principles

ATLAS must follow these principles:

- **Clarity over complexity:** The user should quickly understand what needs attention.
- **Action over planning:** Planning should lead to actual work.
- **Realistic productivity:** The application should accommodate low-energy days and changing circumstances.
- **User control:** The user makes final decisions about priorities and plans.
- **Accountability without punishment:** The system should encourage reflection without guilt or shame.
- **Accountability with agency:** Guards and momentum mechanics are opt-in, bounded, and never punitive.
- **Minimal distractions:** The interface should avoid unnecessary notifications, animations, and gamification.
- **AI as an assistant:** AI should support decision-making, not replace user judgment.
- **Local-first where practical:** Data and AI stay local unless an external service is explicitly approved.

---

# 2. Product Scope

## 2.1 Core Modules

ATLAS is planned to contain the following modules:

1. Today (Dashboard and Daily Plan)
2. Project Management
3. Task Management (including optional one-level subtasks)
4. Idea Inbox
5. Daily Planning and Prioritization (with plan history)
6. Focus Workspace
7. Accountability, Momentum, and Review
8. AI Assistant (inline actions)
9. Calendar Export
10. Notifications
11. Accounts and Access
12. Data Export and Backup
13. Settings and Preferences

These modules will be developed incrementally.

## 2.2 Initial Development Scope – Milestone 1

Milestone 1 focuses on establishing a functional application foundation.

It must include:

- Application structure and navigation.
- Dashboard interface.
- Project creation, viewing, updating, and deletion.
- Task creation, viewing, updating, and deletion.
- Project-task relationships, including standalone tasks.
- User-scoped data model (`users` table plus ownership columns) with a bootstrap account. The login interface is delivered in a later milestone.
- PostgreSQL database integration.
- FastAPI backend.
- React frontend integration.
- Database migrations.
- Basic validation and error handling.
- Automated tests and setup documentation.

Milestone 1 does not include authentication UI, daily planning, subtasks, focus sessions, momentum, export, calendar integration, or AI integration.

---

# 3. Functional Requirements

## 3.1 Dashboard

**Purpose:** Provide a centralized overview of the user's current work. The dashboard is presented as the application's **Today** view, with a separate **Overview** summary view for past activity.

Planned functionality:

- Display an overview of active projects.
- Display tasks requiring attention.
- Show recently updated projects.
- Show task completion progress.
- Provide quick access to project and task creation.
- Highlight overdue tasks where applicable.
- Show the portfolio guard status.
- Show momentum status when momentum is enabled, including the current private streak number.
- Provide a clear entry point into daily planning.
- Provide an overview of past activity and access to daily-plan history.

The dashboard should remain simple and avoid overwhelming the user with excessive information.

### Future enhancements

- Current focus session.
- Weekly progress overview.
- Contextual AI recommendations (Milestone 6).

## 3.2 Project Management

**Purpose:** Allow users to organize their work into separate projects.

Each project should contain:

| Field | Description |
|---|---|
| ID | Unique project identifier |
| Owner | Account that owns the project |
| Title | Project name |
| Description | Project details and objectives |
| Status | Planned, Active, On Hold, Completed, Archived |
| Priority | Low, Medium, High |
| Start Date | Optional project start date |
| Target Date | Optional expected completion date |
| Created At | Creation timestamp |
| Updated At | Last modification timestamp |

### Functional requirements

- Create a project.
- View all projects owned by the current account.
- View individual project details.
- Edit project information.
- Change project status.
- Delete a project with appropriate confirmation.
- Filter projects by status and priority.
- View tasks associated with a project.
- Track project progress based on associated tasks.
- Apply the portfolio guard when creating a new Active project.

### Business rules

- Every project must have a title.
- Project titles cannot be empty.
- Projects should have a valid status and priority.
- Deleting a project must not unexpectedly delete unrelated data.
- Deleting a project sets the `project_id` of its tasks to `NULL` so they become standalone tasks.
- Creating a new Active project while at the active-project limit requires the user to archive an existing project, set one to On Hold, or park the idea in the Idea Inbox first.
- The active-project limit is configurable and defaults to three.

## 3.3 Task Management

**Purpose:** Allow users to organize project work into manageable actions.

Each task should contain:

| Field | Description |
|---|---|
| ID | Unique task identifier |
| Owner | Account that owns the task |
| Project ID | Associated project; optional for standalone tasks |
| Parent Task ID | Optional parent task for a one-level subtask |
| Title | Task name |
| Description | Additional task details |
| Status | Todo, In Progress, Completed |
| Priority | Low, Medium, High |
| Due Date | Optional deadline |
| Estimated Duration | Optional estimated time in minutes |
| Created At | Creation timestamp |
| Updated At | Last modification timestamp |
| Completed At | Optional completion timestamp |

### Functional requirements

- Create a task.
- View all tasks owned by the current account.
- View task details.
- Edit a task.
- Delete a task with confirmation.
- Change task status.
- Assign a task to a project.
- Create an optional one-level subtask.
- View subtask progress on the parent task.
- Filter tasks by status, priority, and project.
- Sort tasks by due date, priority, or creation date.
- Identify overdue tasks.
- View tasks within an individual project.

### Business rules

- Every task must have a title.
- A task may belong to a project or exist independently.
- A task may have one parent task or no parent.
- Subtasks are limited to one level: a subtask cannot itself have subtasks, and a parent cannot be turned into a subtask.
- A subtask inherits its parent's project.
- Completing a task records its completion timestamp.
- Reopening a completed task clears its completion timestamp.
- Parent completion is manual. The system must not silently complete a parent when all subtasks are done.
- Task priority is independent of project priority.
- When a task has subtasks, its displayed estimate is the sum of its subtasks' estimates and its own estimate is ignored for planning.

## 3.4 Daily Planning and Prioritization

**Purpose:** Help users determine what they should work on during a particular day.

Planned functionality:

- Create or open a plan for a specific date.
- Select tasks for the day from existing tasks.
- Mark exactly one task as the most important task (MIT).
- Set a realistic daily workload based on estimated durations.
- Break larger tasks into smaller tasks or one-level subtasks.
- Review and carry forward incomplete tasks from previous days.
- Adjust daily plans when circumstances change.
- Keep plan history: each date's plan is stored and past plans are read-only.
- Provide a summary of past activity and access to past plans.
- Snapshot task title and planned minutes in plan items so history stays meaningful if a task is renamed or deleted.

### AI-assisted functionality

The AI assistant may:

- Recommend a manageable daily task list.
- Identify potentially unrealistic workloads.
- Suggest which task should be prioritized.
- Break larger tasks into smaller steps.
- Explain why a particular task may deserve attention.

AI recommendations must remain optional and require user approval before changing saved plans. Daily planning itself must work without AI.

## 3.5 Focus Workspace

**Purpose:** Provide a distraction-reduced environment for completing individual tasks.

Planned functionality:

- Select a task to work on.
- Optionally set a planned session duration.
- Display the current task and its description.
- Start, pause, resume, and finish a focus session.
- Record actual focus session duration, excluding pauses.
- Persist the active session server-side so a page refresh does not lose it.
- Provide a small floating timer that remains visible while the user works.
- Allow users to record interruptions or distractions.
- Provide a simple session summary.
- Retain per-task data for later analysis: planned versus actual duration, interruption count, and completion.

The focus system must not force users into a fixed Pomodoro schedule.

## 3.6 Accountability, Momentum, and Reflection

**Purpose:** Help users understand their work patterns and maintain consistency without punishment.

Planned functionality:

- Daily reflection.
- Record completed work.
- Record blockers and difficulties.
- Record distractions or reasons for task delays.
- Review unfinished tasks.
- View weekly progress.
- Identify recurring obstacles.
- Optional momentum tracking.
- Portfolio guard and workload guard.

### Momentum rules

Momentum is opt-in and off by default.

- A day counts as kept when the MIT is completed, the user explicitly declares a rest day, or a freeze token is applied.
- Freeze tokens are earned at a rate of one per five completed planned tasks.
- The freeze bank holds at most three tokens.
- A freeze is applied automatically to a missed day and is shown quietly, never as a punishment or a red warning.
- A private current streak number is shown when momentum is enabled. It counts consecutive kept days.
- A rest day or an applied freeze keeps the streak intact quietly, without a special celebration.
- If a day is missed without a freeze, the streak restarts with neutral wording. There is no countdown, red warning, or loss framing.
- Streaks are private to the account. There is no public streak, leaderboard, or comparison with other accounts.
- The user may disable momentum at any time without losing historical outcomes.

### Guards

- **Portfolio guard (hard, narrow):** creating a new Active project at the active-project limit requires archiving, setting On Hold, or parking as an idea.
- **Workload guard (soft):** when planned minutes exceed the day's capacity, the interface shows a non-blocking warning and suggests trimming the plan.
- Guards must not block editing, completing, or deleting existing work.

The system should encourage constructive reflection rather than judging the user's performance.

## 3.7 AI Assistant

**Purpose:** Provide contextual assistance with planning, prioritization, task breakdown, and reflection through inline actions.

AI appears as contextual actions inside existing screens. There is no general-purpose chat destination.

The AI assistant should understand relevant application context, including:

- Active projects.
- Project objectives.
- Existing tasks and subtasks.
- Task priorities.
- Deadlines.
- Daily plans and their history.
- Previous reflections.
- Focus session summaries.

### Planned AI capabilities

1. Natural-language task creation proposals.
2. Task breakdown and clarification.
3. Daily planning recommendations.
4. Priority suggestions with rationale.
5. Project progress summaries.
6. Reflection assistance.
7. Identification of competing project commitments.
8. Suggestions for managing distractions and new project ideas.

### AI interaction principles

- AI must not automatically change project or task data.
- AI-generated actions must be validated by the backend.
- Users must explicitly approve proposed changes.
- AI responses should use available application context.
- AI should acknowledge uncertainty.
- AI should not invent task completion or progress.
- AI should not shame users for missed deadlines.
- AI should not encourage users to create unnecessary new projects.
- AI must not be required for any core workflow.

### Local AI requirements

- The initial AI architecture supports local inference through Ollama.
- The application communicates with the AI model through the FastAPI backend, never directly from the frontend.
- The AI model must never receive unrestricted database access.
- The backend remains responsible for data access, validation, permissions, and business logic.
- The confirmed model is Llama 3.2.

## 3.8 Accounts and Access

**Purpose:** Protect each personal workspace and keep accounts isolated.

Planned functionality:

- Register an account.
- Log in and log out.
- View the current account.
- Delete an account and its owned data.
- Reset a password through a local command-line operation.

### Rules

- Passwords are hashed with Argon2id.
- Sessions use HttpOnly, SameSite cookies.
- Every data query is scoped to the current account.
- Unauthenticated requests receive `401`.
- Access to another account's resources is denied without revealing existence.
- Registration and login attempts are rate-limited.
- Registration is open by default. Deployments may require an invite code to limit abuse on free tiers.
- Email verification and email-based password reset are not required for the initial release.
- There are no shared workspaces, roles, or invitations in the current scope.
- Account deletion is destructive and requires explicit confirmation.

## 3.9 Idea Inbox

**Purpose:** Capture new project ideas without abandoning current work.

Planned functionality:

- Capture an idea with a title and an optional note.
- List parked ideas.
- Keep an idea parked indefinitely.
- Promote an idea into a project.
- Discard an idea.
- Retain discarded ideas for history until explicitly purged.

### Rules

- Only a title is required.
- Promotion creates a project and links it to the idea.
- The Idea Inbox must work without AI.

## 3.10 Data Export and Backup

**Purpose:** Give the user ownership of their data and a recovery path.

Planned functionality:

- Export all owned data as a JSON bundle.
- Export per-entity CSV files.
- Include a schema version and export timestamp.
- Restrict export to the current account.
- Export deterministically, without AI.

## 3.11 Calendar Export

**Purpose:** Make planned and due work visible in the user's calendar.

Planned functionality:

- Export tasks and planned work as an ICS file.
- Provide a tokenized ICS feed URL for calendar subscription.
- Use stable event identifiers and increment the sequence on updates.
- Represent due dates and planned dates as calendar events.
- Allow the user to revoke and regenerate the feed token.

### Rules

- ICS export is deterministic.
- The feed token is a secret and must never be exposed in logs or the frontend bundle.
- Two-way calendar synchronization is not part of the current scope.

## 3.12 Notifications

**Purpose:** Remind the user of planned work without adding a complex notification platform.

Planned functionality:

- Send reminders through a free channel: ntfy (default) or Telegram.
- Deterministic triggers only: missing daily plan, MIT not started, due-today tasks, close-out.
- Deduplicate per account, event, and day.
- Respect quiet hours and a daily cap.
- Provide a dispatch endpoint protected by a shared secret for external schedulers.
- Send minimal content so a public channel does not leak task details.
- Allow each account to configure its own channel and destination.

### Rules

- No paid push service.
- Notification topics and bot tokens are secrets.
- Notifications are optional; core workflows never depend on them.
- A free scheduler, such as a scheduled CI job, may call the dispatch endpoint when the backend host sleeps.

## 3.13 Settings and Preferences

**Purpose:** Let each account adjust planning and reminder behavior without changing core data.

Planned functionality:

- Configure the active-project limit and daily capacity.
- Opt in or out of momentum.
- Configure notification channel, destination, quiet hours, and daily cap.
- Configure time zone and week start.
- Manage the calendar feed token.

### Rules

- Settings apply only to the current account.
- Disabling a feature never deletes existing data.
- Core workflows must remain usable with default settings.

---

# 4. Non-Functional Requirements

## 4.1 Performance

- The application should load its primary interface without unnecessary delays.
- API requests should be reasonably responsive for normal personal workloads.
- Database queries should be efficient and scoped to the current account.
- AI response time should be communicated clearly when local inference is slow.
- AI must never be on the critical path of a core workflow.

## 4.2 Usability

- The interface should be intuitive and easy to navigate.
- Common actions should require minimal steps.
- Forms should provide clear validation messages.
- Empty states should explain what the user can do next.
- The application should be responsive across desktop and mobile screen sizes.
- Daily planning and the focus timer should remain usable on a phone-sized screen.

## 4.3 Reliability

- Database operations should preserve data consistency.
- Backend errors should be handled gracefully.
- Invalid requests should return meaningful error responses.
- Application failures should not silently discard user data.
- An active focus session should survive a page refresh.
- Database migrations should be version-controlled.
- Authentication sessions should expire predictably and be revocable.

## 4.4 Maintainability

- Use modular frontend and backend structures.
- Separate API routes, business logic, database models, and schemas.
- Follow consistent naming conventions.
- Include appropriate documentation.
- Write automated tests for important functionality.
- Avoid unnecessary architectural complexity.
- Keep AI code isolated behind a service boundary.

## 4.5 Privacy and Security

- Keep database credentials and configuration in environment variables.
- Never expose secrets in frontend code.
- Validate and sanitize user input.
- Avoid logging sensitive information.
- Enforce per-account data isolation on every query.
- Use HttpOnly cookies and Argon2id password hashing.
- Require HTTPS whenever the backend is reachable beyond localhost.
- Prefer a single-origin deployment so session cookies remain `SameSite=Lax`. If frontend and backend are split across origins, use `SameSite=None; Secure` and exact-origin CORS.
- Enforce rate limits and quotas appropriate to free-tier resource limits.
- Protect the notification dispatch endpoint with a shared secret.
- Keep local AI communication behind the backend.
- Do not send private application data to external AI services without explicit user consent.
- Treat calendar feed tokens and notification topics as secrets.

## 4.6 Cost

- The application must prioritize free and open-source technologies.
- There must be no mandatory paid API, subscription, or commercial service dependency.
- External hosted AI models may be used for development assistance, but the application itself is designed around local AI inference.

---

# 5. Technical Requirements

## 5.1 Technology Stack

| Component | Technology |
|---|---|
| Frontend | React |
| Language | TypeScript |
| Frontend tooling | Vite |
| Frontend package manager | pnpm |
| Backend | Python |
| Backend framework | FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy 2.0 |
| Database migrations | Alembic |
| Data validation | Pydantic v2 |
| Authentication | Session cookies + Argon2id |
| Calendar export | ICS |
| Notifications | ntfy or Telegram (free) |
| Local AI runtime | Ollama |
| AI model | Llama 3.2 |
| Containerization | Docker Compose |
| API testing | pytest + httpx |
| Version control | Git |

## 5.2 Architecture

ATLAS uses a modular monolithic architecture.

The frontend communicates with the FastAPI backend through REST APIs.

The backend communicates with PostgreSQL for persistent data storage.

Authentication is enforced at the backend boundary. Every query is scoped to the authenticated account.

In later milestones, the backend communicates with Ollama for AI inference.

### High-level architecture

React + TypeScript Frontend  
↓  
FastAPI Backend (authentication + authorization)  
↓  
Application Services and Business Logic  
↓  
SQLAlchemy ORM  
↓  
PostgreSQL Database

Future AI integration:

FastAPI Backend  
↓  
AI Service Layer  
↓  
Ollama  
↓  
Local Language Model

Supporting services:

- Calendar export service (ICS generation).
- Export service (JSON and CSV).
- Notification dispatcher for free channels.

## 5.3 Development Environment

The initial development environment:

- Windows operating system.
- Visual Studio Code or OpenCode Desktop.
- Python virtual environment.
- Node.js and pnpm.
- Docker Desktop.
- PostgreSQL through Docker Compose.
- Git for version control.

Remote or mobile access must use HTTPS. The backend must not be exposed directly to the public internet without TLS and authentication.

### Deployment target

ATLAS is a portfolio project and must remain deployable on free-tier infrastructure:

- Prefer one backend service that also serves the built frontend, so cookies stay same-origin.
- Use a free PostgreSQL provider with connection pooling.
- Configure secrets through the host's environment variables, never in the repository.
- Accept and document free-tier constraints such as cold starts and storage limits.
- Use an external free scheduler, such as a scheduled CI job, for notifications if the host sleeps.

The development setup should be documented so the project can be started consistently.

---

# 6. Data Requirements

The database supports the following entities:

1. Users
2. Sessions
3. Projects
4. Tasks
5. Ideas
6. Daily Plans
7. Daily Plan Items
8. Focus Sessions
9. Focus Interruptions
10. Daily Reflections
11. Commitment Settings
12. Daily Outcomes
13. Notification Settings
14. Notification Log
15. AI Proposals (Milestone 6)

### Relationships

- One user owns many projects, tasks, ideas, plans, focus sessions, reflections, and outcomes.
- One project contains many tasks.
- A task may belong to one project or exist independently.
- A task may have one parent task and many subtasks, limited to one level.
- One daily plan contains many plan items.
- A plan item references a task and stores a snapshot of its title and planned minutes.
- One focus session belongs to a task and may contain many interruptions.
- One user has one notification settings row and many notification log rows.

### Ownership and deletion rules

- Every user-owned row carries `user_id`.
- Deleting an account deletes its owned data.
- Deleting a project sets `tasks.project_id` to `NULL`.
- Deleting a parent task cascades to its subtasks.
- Deleting a task sets `daily_plan_items.task_id` to `NULL` while preserving the snapshot fields.

### Derived data

The following are computed, not stored:

- Project progress.
- Overdue status.
- Daily workload totals.
- Weekly completion counts.
- Momentum state, derived from daily outcomes and the freeze ledger.

Database design should support future expansion without prematurely implementing unapproved entities.

---

# 7. User Interface Requirements

## 7.1 Design Direction

ATLAS should have a clean, modern, minimal, and distraction-free interface.

The visual experience should prioritize:

- Clear information hierarchy.
- Readable typography.
- Consistent spacing.
- Simple navigation.
- Useful visual indicators.
- Minimal decorative elements.
- Calm, non-punitive feedback.

## 7.2 Primary Navigation

The planned navigation structure:

- Today
- Projects
- Tasks
- Inbox
- Daily Plan
- Focus
- Reflect
- Calendar
- Settings
- Account

Overview is a view of Today, reached through a Today / Overview switch rather than a separate navigation item. Daily-plan history is reached per date and from Overview.

AI is accessed through inline actions, not a navigation destination.

Features not implemented yet should not be presented as fully functional.

## 7.3 Dashboard Layout

The Today view should eventually include:

- Welcome or daily context section.
- Today's priorities.
- Active project overview.
- Tasks requiring attention.
- Progress overview.
- Portfolio guard status.
- Momentum status and private streak number when enabled.
- Quick action buttons.

The Overview view should eventually include:

- Private streak number and freeze bank.
- Recent daily plans with links to their history.
- Summary counts for completed tasks, kept MITs, focus time, and plan follow-through.
- Recurring obstacles.
- Focus time by project, limited to a few simple bars.

The dashboard should avoid excessive charts, widget grids, and analytics that do not lead to a decision.

The first milestone may use a simplified version of this layout.

### Approved visual direction

- Sage is the action color; apricot is reserved for the MIT.
- Fraunces is used for display text and Inter for interface text.
- "Reflect" is the navigation label for daily reflection and weekly review.
- A visible, private streak number is permitted; it is never public or punitive.

---

# 8. Development Milestones

## Milestone 1 – Application Foundation

**Objective:** Build a functional application for managing projects and tasks on a user-scoped foundation.

Deliverables:

- Repository audit.
- Development instructions.
- Frontend application shell.
- Dashboard and navigation.
- PostgreSQL Docker configuration.
- FastAPI application.
- Database connectivity.
- SQLAlchemy models for users, projects, and tasks.
- Alembic migrations.
- User-scoped ownership columns and a bootstrap account.
- Project CRUD APIs.
- Task CRUD APIs.
- Frontend integration.
- Basic automated tests.
- Setup documentation.

**Completion criteria:** A user can create, view, update, and delete projects and tasks through the frontend, with changes persisted in PostgreSQL and every row owned by an account.

## Milestone 2 – Planning, Subtasks, and Commitment Guard

**Objective:** Introduce structured daily planning with history, optional subtasks, and commitment mechanics.

Deliverables:

- Daily plan and plan item models with snapshots.
- Daily planning interface.
- Daily task selection.
- Most important task selection.
- Daily workload overview.
- Carry-forward handling for incomplete tasks.
- One-level optional subtasks.
- Portfolio guard.
- Workload warning.
- Opt-in momentum streak with freeze tokens and rest days.
- Tests.

**Completion criteria:** A user can plan a day with one MIT, carry unfinished work forward, add subtasks to a task, and create Active projects only within the configured portfolio limit.

## Milestone 3 – Accounts, Idea Inbox, and Export

**Objective:** Secure multi-account access, capture ideas, and give users ownership of their data.

Deliverables:

- Registration, login, logout, and current-account endpoints.
- Session cookies and Argon2id hashing.
- Per-account data isolation.
- Protected API routes.
- Login and registration interface.
- Idea Inbox.
- Idea promotion to projects.
- JSON and CSV export.
- Account deletion.
- Authentication and isolation tests.
- Free-tier deployment: one HTTPS service serving the built frontend, a free PostgreSQL provider, and environment-managed secrets.

**Completion criteria:** Two accounts cannot see each other's data on a public HTTPS demo; export restores a complete account; a parked idea can be promoted to a project.

## Milestone 4 – Focus and Review

**Objective:** Help users execute work and reflect constructively.

Deliverables:

- Focus workspace.
- Planned-duration focus sessions.
- Server-persisted active session.
- Floating timer.
- Pause, resume, and finish behavior.
- Interruption recording.
- Daily reflections.
- Weekly progress summaries.
- Basic deterministic insights.
- Tests.

**Completion criteria:** A user can run a task-linked session, see planned versus actual duration, and complete a daily reflection that feeds a weekly summary.

## Milestone 5 – Calendar and Notifications

**Objective:** Make planned and due work visible in external calendars and send free, deterministic reminders.

Deliverables:

- ICS generation.
- ICS file download.
- Tokenized ICS feed.
- Stable event identifiers and sequence handling.
- Feed token rotation.
- Notification settings per account.
- Free channel adapters: ntfy and Telegram.
- Deterministic notification triggers.
- Deduplication, quiet hours, and daily cap.
- Secret-protected dispatch endpoint for external schedulers.
- Notification log.
- Tests with mocked outbound calls.

**Completion criteria:** A generated calendar imports or subscribes successfully and updates when tasks change; a configured free notification channel receives a deterministic reminder exactly once.

## Milestone 6 – AI Integration

**Objective:** Introduce contextual, inline AI assistance with explicit approval.

Deliverables:

- Ollama integration.
- AI service layer.
- Context retrieval.
- Natural-language task proposals.
- Task breakdown assistance.
- Daily planning recommendations.
- Priority rationale.
- Reflection assistance.
- User confirmation workflow.
- AI error handling and response validation.
- Mocked AI tests.

**Completion criteria:** AI produces validated proposals only; the user approves each change; no automated data mutation occurs; core workflows still work without AI.

## Milestone 7 – Refinement

**Objective:** Improve usability, reliability, and overall experience.

Deliverables:

- UI refinements.
- Performance improvements.
- Additional tests.
- Better error handling.
- Data backup and recovery verification.
- Documentation.
- Final application review.

**Completion criteria:** No critical known bugs; documented setup and recovery; tests pass.

---

# 9. Out of Scope for Initial Development

The following must not be implemented unless explicitly approved later:

- Shared workspaces, roles, invitations, and team collaboration.
- Cloud synchronization.
- Paid AI API integrations.
- Microservices architecture.
- Complex AI agent frameworks.
- Autonomous AI database modification.
- Automatic task scheduling.
- Social features.
- Excessive gamification. Bounded, opt-in momentum is in scope; public streaks, leaderboards, and loss-aversion mechanics are not.
- Paid notification services. Free channels only.
- Mobile native applications.
- Two-way calendar synchronization.
- Arbitrary-depth or nested subtasks.
- Email-based password reset. Use a local command-line reset instead.

---

# 10. Acceptance Criteria

The application will be considered successful when:

1. The frontend starts successfully.
2. The FastAPI backend starts successfully.
3. PostgreSQL runs through Docker Compose.
4. The backend can connect to PostgreSQL.
5. Database migrations execute successfully.
6. Projects can be created, viewed, updated, and deleted.
7. Tasks can be created, viewed, updated, and deleted.
8. Tasks can be associated with projects.
9. Frontend changes are persisted in the database.
10. Invalid input is handled correctly.
11. API endpoints have appropriate tests.
12. The application can be set up using documented instructions.
13. No mandatory paid service is required.
14. Every data row is scoped to an account.
15. Two accounts cannot access each other's data.
16. Optional one-level subtasks work and parent progress is visible.
17. A daily plan can be created with one MIT and carried forward with history preserved.
18. The portfolio guard and workload warning behave as specified.
19. Data can be exported as JSON and CSV.
20. Tasks can be exported as an ICS calendar feed.
21. AI proposals are validated and applied only after user approval.
22. A free notification channel can be configured and receives deterministic reminders exactly once.
23. A public HTTPS demo runs on free-tier services with at least two isolated accounts.
24. Today offers separate Today and Overview views, and daily-plan history is viewable per date.
25. When momentum is enabled, a private streak number is visible and reset messaging is neutral.

---

# 11. Development Guidelines for AI Coding Agents

AI coding agents such as OpenCode may assist with implementation.

They must follow these rules:

1. Inspect the existing repository before making changes.
2. Treat this document and any existing approved requirements as the product source of truth.
3. Preserve existing working code and configurations.
4. Do not replace existing files without understanding their purpose.
5. Implement one logical feature at a time.
6. Ask for clarification when requirements conflict or are ambiguous.
7. Do not introduce unnecessary dependencies.
8. Do not introduce architectural complexity without justification.
9. Use Alembic for database schema migrations.
10. Keep business logic in the backend.
11. Scope every data access to the authenticated account.
12. Validate all AI-generated structured outputs.
13. Never allow AI models unrestricted database access.
14. Run relevant tests after implementation.
15. Report modified files, implementation details, test results, and known limitations.
16. Do not claim a feature is complete unless it has been verified.

---

# 12. Future Considerations

The following ideas may be evaluated after the core application is stable:

- Personal productivity pattern analysis.
- Intelligent workload recommendations.
- Adaptive planning based on available time and energy.
- Weekly and monthly reviews beyond the initial weekly summary.
- Two-way calendar synchronization.
- Deeper AI capabilities.
- Shared workspaces, if multi-user collaboration is ever approved.
- Email verification and password reset, if an email service is approved.

These are potential extensions, not commitments for the initial release.

---

# 13. Document Status

**Status:** Approved scope revision (v1.3).

This document establishes the product vision, technical direction, and development boundaries for ATLAS.

Requirements may be refined as implementation progresses. Changes must be documented rather than introduced implicitly during development.

**Primary development objective:** Build a reliable, useful personal productivity system incrementally, starting with a working, account-scoped project and task management foundation.

---

# 14. Revision History

| Version | Date | Change |
|---|---|---|
| 1.0 | Initial draft | Original SRS: single-user foundation, milestones M1–M5. |
| 1.1 | 2026-12-10 | Owner-approved scope revision: multi-account authentication with isolated data; one-level optional subtasks; daily-plan history with snapshots; planned-duration focus sessions with a persistent floating timer; portfolio guard, workload warning, and opt-in momentum with freezes and rest days; Idea Inbox; JSON/CSV export; ICS calendar export; inline-only AI; milestones renumbered to M1–M7. |
| 1.2 | 2026-12-10 | Promoted notifications to a committed milestone (M5) using free channels (ntfy or Telegram) with a secret-protected dispatch endpoint; confirmed ICS-only calendar export; added free-tier multi-account portfolio deployment requirements, including single-origin preference, rate limits, and protection against prompt dispatch. No paid services are required. |
| 1.3 | 2026-12-14 | Approved experience decisions: Dashboard and Daily Plan merge into Today with separate Today and Overview views; daily-plan history remains per date; a visible private momentum streak number accompanies the freeze bank; sage and apricot palette; "Reflect" navigation label; Fraunces + Inter typography. |
