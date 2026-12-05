# ATLAS – Software Requirements Specification (SRS)

**Project Name:** ATLAS  
**Document Type:** Software Requirements Specification  
**Version:** 1.0 – Initial Draft  
**Project Type:** Personal Productivity and AI-Assisted Focus Management Web Application  
**Development Approach:** Incremental, milestone-based development  
**Primary User:** Individual user (initially single-user)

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

ATLAS will combine traditional productivity management features with AI-assisted guidance to help users plan work, identify priorities, reflect on progress, and remain accountable.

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

The initial version is intended for an individual who:

- Manages multiple personal or professional projects.
- Is learning new skills or developing a career.
- Works independently on projects.
- Has difficulty maintaining focus and consistency.
- Wants structured guidance without rigid productivity rules.

The initial application will be designed for a single user. Multi-user support and authentication are outside the initial development scope.

## 1.4 Product Principles

ATLAS must follow these principles:

- **Clarity over complexity:** The user should quickly understand what needs attention.
- **Action over planning:** Planning should lead to actual work.
- **Realistic productivity:** The application should accommodate low-energy days and changing circumstances.
- **User control:** The user makes final decisions about priorities and plans.
- **Accountability without punishment:** The system should encourage reflection without guilt or shame.
- **Minimal distractions:** The interface should avoid unnecessary notifications, animations, and gamification.
- **AI as an assistant:** AI should support decision-making, not replace user judgment.

---

# 2. Product Scope

## 2.1 Core Modules

ATLAS is planned to contain the following modules:

1. Dashboard
2. Project Management
3. Task Management
4. Daily Planning and Prioritization
5. Focus Workspace
6. Accountability and Progress Tracking
7. AI Assistant
8. Settings and Preferences

These modules will be developed incrementally.

## 2.2 Initial Development Scope – Milestone 1

Milestone 1 focuses on establishing a functional application foundation.

It must include:

- Application structure and navigation.
- Dashboard interface.
- Project creation, viewing, updating, and deletion.
- Task creation, viewing, updating, and deletion.
- Project-task relationships.
- PostgreSQL database integration.
- FastAPI backend.
- React frontend integration.
- Database migrations.
- Basic validation and error handling.
- Automated tests and setup documentation.

Daily planning, focus sessions, advanced analytics, and AI integration will be developed in later milestones.

---

# 3. Functional Requirements

## 3.1 Dashboard

**Purpose:** Provide a centralized overview of the user's current work.

Planned functionality:

- Display an overview of active projects.
- Display tasks requiring attention.
- Show recently updated projects.
- Show task completion progress.
- Provide quick access to project and task creation.
- Highlight overdue tasks where applicable.
- Provide a clear entry point into daily planning.

The dashboard should remain simple and avoid overwhelming the user with excessive information.

### Future enhancements

- Daily priority summary.
- Current focus session.
- Weekly progress overview.
- AI-generated daily recommendations.

## 3.2 Project Management

**Purpose:** Allow users to organize their work into separate projects.

Each project should contain:

| Field | Description |
|---|---|
| ID | Unique project identifier |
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
- View all projects.
- View individual project details.
- Edit project information.
- Change project status.
- Delete a project with appropriate confirmation.
- Filter projects by status and priority.
- View tasks associated with a project.
- Track project progress based on associated tasks.

### Business rules

- Every project must have a title.
- Project titles cannot be empty.
- Projects should have a valid status and priority.
- Deleting a project must not unexpectedly delete unrelated data.
- The application must define and consistently apply a policy for tasks belonging to a deleted project.

## 3.3 Task Management

**Purpose:** Allow users to organize project work into manageable actions.

Each task should contain:

| Field | Description |
|---|---|
| ID | Unique task identifier |
| Project ID | Associated project, optional for standalone tasks |
| Title | Task name |
| Description | Additional task details |
| Status | Todo, In Progress, Completed |
| Priority | Low, Medium, High |
| Due Date | Optional deadline |
| Estimated Duration | Optional estimated time |
| Created At | Creation timestamp |
| Updated At | Last modification timestamp |
| Completed At | Optional completion timestamp |

### Functional requirements

- Create a task.
- View all tasks.
- View task details.
- Edit a task.
- Delete a task with confirmation.
- Change task status.
- Assign a task to a project.
- Filter tasks by status, priority, and project.
- Sort tasks by due date, priority, or creation date.
- Identify overdue tasks.
- View tasks within an individual project.

### Business rules

- Every task must have a title.
- A task may belong to a project or exist independently.
- Completing a task should record its completion timestamp.
- Reopening a completed task should update its completion state appropriately.
- Task priority must be independent of project priority.

## 3.4 Daily Planning and Prioritization

**Purpose:** Help users determine what they should work on during a particular day.

Planned functionality:

- Select tasks for the day.
- Identify the most important task.
- Set a realistic daily workload.
- Break larger tasks into smaller actions.
- Review incomplete tasks from previous days.
- Adjust daily plans when circumstances change.

### AI-assisted functionality

The AI assistant may:

- Recommend a manageable daily task list.
- Identify potentially unrealistic workloads.
- Suggest which task should be prioritized.
- Break larger tasks into smaller steps.
- Explain why a particular task may deserve attention.

AI recommendations must remain optional and require user approval before changing saved plans.

## 3.5 Focus Workspace

**Purpose:** Provide a distraction-reduced environment for completing individual tasks.

Planned functionality:

- Select a task to work on.
- Display the current task and its description.
- Start, pause, resume, and finish a focus session.
- Record focus session duration.
- Allow users to record interruptions or distractions.
- Provide a simple session summary.

The initial focus system should not force users into a fixed Pomodoro schedule.

## 3.6 Accountability and Reflection

**Purpose:** Help users understand their work patterns and maintain consistency.

Planned functionality:

- Daily reflection.
- Record completed work.
- Record blockers and difficulties.
- Record distractions or reasons for task delays.
- Review unfinished tasks.
- View weekly progress.
- Identify recurring obstacles.

The system should encourage constructive reflection rather than judging the user's performance.

## 3.7 AI Assistant

**Purpose:** Provide contextual assistance with planning, prioritization, task breakdown, and reflection.

The AI assistant should eventually understand relevant application context, including:

- Active projects.
- Project objectives.
- Existing tasks.
- Task priorities.
- Deadlines.
- Daily plans.
- Previous reflections.
- Focus session summaries.

### Planned AI capabilities

1. Natural-language task creation proposals.
2. Task breakdown and clarification.
3. Daily planning recommendations.
4. Priority suggestions.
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

### Local AI requirements

The initial AI architecture should support local inference through Ollama.

The application should communicate with the AI model through the FastAPI backend rather than directly from the frontend.

The AI model must never receive unrestricted database access.

The backend must remain responsible for data access, validation, permissions, and business logic.

---

# 4. Non-Functional Requirements

## 4.1 Performance

- The application should load its primary interface without unnecessary delays.
- API requests should be reasonably responsive for normal personal workloads.
- Database queries should be efficient.
- AI response time should be communicated clearly when local inference is slow.

## 4.2 Usability

- The interface should be intuitive and easy to navigate.
- Common actions should require minimal steps.
- Forms should provide clear validation messages.
- Empty states should explain what the user can do next.
- The application should be responsive across desktop and mobile screen sizes.

## 4.3 Reliability

- Database operations should preserve data consistency.
- Backend errors should be handled gracefully.
- Invalid requests should return meaningful error responses.
- Application failures should not silently discard user data.
- Database migrations should be version-controlled.

## 4.4 Maintainability

- Use modular frontend and backend structures.
- Separate API routes, business logic, database models, and schemas.
- Follow consistent naming conventions.
- Include appropriate documentation.
- Write automated tests for important functionality.
- Avoid unnecessary architectural complexity.

## 4.5 Privacy and Security

- Keep database credentials and configuration in environment variables.
- Never expose secrets in frontend code.
- Validate and sanitize user input.
- Avoid logging sensitive information.
- Keep local AI communication behind the backend.
- Do not send private application data to external AI services without explicit user consent.

## 4.6 Cost

The application must prioritize free and open-source technologies.

There must be no mandatory paid API, subscription, or commercial service dependency.

External hosted AI models may be used for development assistance, but the ATLAS application itself should be designed around local AI inference.

---

# 5. Technical Requirements

## 5.1 Technology Stack

| Component | Technology |
|---|---|
| Frontend | React |
| Language | TypeScript |
| Frontend tooling | Vite |
| Backend | Python |
| Backend framework | FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy 2.0 |
| Database migrations | Alembic |
| Data validation | Pydantic v2 |
| Local AI runtime | Ollama |
| AI model | To be evaluated |
| Containerization | Docker Compose |
| API testing | Postman or equivalent |
| Version control | Git |

## 5.2 Architecture

ATLAS will initially use a modular monolithic architecture.

The frontend communicates with the FastAPI backend through REST APIs.

The backend communicates with PostgreSQL for persistent data storage.

In later milestones, the backend will communicate with Ollama for AI inference.

### High-level architecture

React + TypeScript Frontend  
↓  
FastAPI Backend  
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

## 5.3 Development Environment

The initial development environment:

- Windows operating system.
- Visual Studio Code or OpenCode Desktop.
- Python virtual environment.
- Node.js and npm.
- Docker Desktop.
- PostgreSQL through Docker Compose.
- Git for version control.

The development setup should be documented so the project can be started consistently.

---

# 6. Data Requirements

The initial database should support the following primary entities:

1. Projects
2. Tasks

Future entities may include:

3. Daily Plans
4. Focus Sessions
5. Daily Reflections
6. Task Subtasks
7. AI Interaction History

### Initial relationships

- One project can contain multiple tasks.
- A task may belong to one project.
- A task may also exist independently of a project.

Database design should support future expansion without prematurely implementing every planned entity.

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

## 7.2 Primary Navigation

The planned navigation structure:

- Dashboard
- Projects
- Tasks
- Daily Plan
- Focus
- Reflections
- AI Assistant
- Settings

Features not implemented yet should not be presented as fully functional.

## 7.3 Dashboard Layout

The dashboard should eventually include:

- Welcome or daily context section.
- Today's priorities.
- Active project overview.
- Tasks requiring attention.
- Progress overview.
- Quick action buttons.

The first milestone may use a simplified version of this layout.

---

# 8. Development Milestones

## Milestone 1 – Application Foundation

**Objective:** Build a functional application for managing projects and tasks.

Deliverables:

- Repository audit.
- Development instructions.
- Frontend application shell.
- Dashboard and navigation.
- PostgreSQL Docker configuration.
- FastAPI application.
- Database connectivity.
- SQLAlchemy models.
- Alembic migrations.
- Project CRUD APIs.
- Task CRUD APIs.
- Frontend integration.
- Basic automated tests.
- Setup documentation.

**Completion criteria:**

A user can create, view, update, and delete projects and tasks through the frontend, with changes persisted in PostgreSQL.

## Milestone 2 – Planning and Prioritization

**Objective:** Introduce structured daily planning.

Deliverables:

- Daily planning interface.
- Daily task selection.
- Priority management.
- Task breakdown.
- Daily workload overview.
- Carry-forward handling for incomplete tasks.

## Milestone 3 – Focus and Accountability

**Objective:** Help users work consistently and understand their progress.

Deliverables:

- Focus workspace.
- Focus session tracking.
- Interruption recording.
- Daily reflections.
- Weekly progress summaries.
- Basic productivity insights.

## Milestone 4 – AI Integration

**Objective:** Introduce contextual AI assistance.

Deliverables:

- Ollama integration.
- AI service layer.
- Context retrieval.
- Natural-language task proposals.
- Task breakdown assistance.
- Daily planning recommendations.
- User confirmation workflow.
- AI error handling and response validation.

## Milestone 5 – Refinement

**Objective:** Improve usability, reliability, and overall experience.

Deliverables:

- UI refinements.
- Performance improvements.
- Additional tests.
- Better error handling.
- Data backup and recovery considerations.
- Documentation.
- Final application review.

---

# 9. Out of Scope for Initial Development

The following should not be implemented during Milestone 1 unless explicitly approved later:

- Multi-user authentication.
- User registration and account management.
- Cloud synchronization.
- Paid AI API integrations.
- Microservices architecture.
- Complex AI agent frameworks.
- Autonomous AI database modification.
- Automatic task scheduling.
- Social features.
- Team collaboration.
- Excessive gamification.
- Complex notification systems.
- Mobile native applications.

These exclusions help keep the initial development focused and achievable.

---

# 10. Acceptance Criteria

The initial application will be considered successful when:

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
11. Validate all AI-generated structured outputs.
12. Never allow AI models unrestricted database access.
13. Run relevant tests after implementation.
14. Report modified files, implementation details, test results, and known limitations.
15. Do not claim a feature is complete unless it has been verified.

---

# 12. Future Considerations

The following ideas may be evaluated after the core application is stable:

- Personal productivity pattern analysis.
- Intelligent workload recommendations.
- Project commitment management.
- A structured inbox for new ideas.
- Weekly and monthly reviews.
- Adaptive planning based on available time and energy.
- Calendar integration.
- Optional reminders.
- Export and backup functionality.
- More advanced local AI capabilities.

These are potential extensions, not commitments for the initial release.

---

# 13. Document Status

**Status:** Initial requirements draft.

This document establishes the initial product vision, technical direction, and development boundaries for ATLAS.

Requirements may be refined as implementation progresses. Changes should be documented rather than introduced implicitly during development.

**Primary development objective:** Build a reliable, useful personal productivity system incrementally, starting with a working project and task management foundation.