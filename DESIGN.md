# ATLAS — UX/UI Design Specification

**Status:** Approved v1.1 — owner decisions confirmed 2026-12-14. No application code is changed by this document.  
**Product source of truth:** `requirements.md` (v1.3).  
**Engineering conventions:** `AGENTS.md`.  
**Scope of this document:** Experience architecture, page design, flows, visual system, responsive behavior, and states.  
**Audience:** Implementers of Milestones 1–7.

**Confirmed on 2026-12-14:** merge Dashboard and Daily Plan into Today with separate Today and Overview views; keep daily-plan history at `/plan/:date`; sage palette; "Reflect" label; visible private streak number; Fraunces + Inter typography.

> Where this document and `requirements.md` disagree, `requirements.md` wins. This document proposes *how* the product looks and behaves, not *what* it must do.

---

## 0. Design thesis

ATLAS is a quiet place to decide what matters and then do it. The interface should reduce the number of decisions on screen, not add more.

**Three feelings to design for**

1. **Calm** — warm neutral surfaces, generous whitespace, one accent, no noise.
2. **Focused** — every screen has one obvious next action; secondary actions recede.
3. **Cute, not childish** — soft shapes, warm serif titles, small line illustrations, gentle microcopy. No mascots, confetti, badges, or streak fireworks.

**The single rule:** if an element does not help the user choose, start, or finish work, it does not belong on the screen.

**What we deliberately avoid**

| Avoid | Instead |
|---|---|
| Multi-widget dashboard | One "Today" page with a short attention list |
| Charts and analytics | Thin progress bars and plain counts |
| Decorative animation | 120–180 ms functional transitions only |
| Notification center | One quiet toast per action, plus opt-in reminders |
| Deep sidebar | 5 primary items, 3 secondary, mobile bottom bar |
| Gamified praise | A soft check and a calm sentence |
| AI chat page | Inline actions inside existing screens |

---

## 1. Comparing the proposed areas with the SRS

The proposed list is a good instinct, but it omits four SRS destinations and splits one screen in two. Here is the reconciliation.

| Proposed area | SRS equivalent | Decision | Why |
|---|---|---|---|
| Dashboard / Today | §3.1 Dashboard + §3.4 Daily Planning | **Merge the default landing into "Today"**, with a **Today / Overview** switch and `/plan/:date` for daily history | Today answers "what now?"; Overview answers "how has it been going?". One landing page, two distinct views, no duplicated decision screen. |
| Projects | §3.2 Project Management | Keep as **Projects** | Matches the SRS and the user's mental model. |
| Project details | §3.2 (detail view) | Keep as **nested route**, not a nav item | Detail pages should never appear in the sidebar. |
| Tasks | §3.3 Task Management | Keep as **Tasks**; task detail is a side panel on desktop | Always-available capture and review. |
| Focus workspace | §3.5 Focus Workspace | Keep as **Focus** | Deserves its own distraction-reduced surface. |
| Daily reflection | §3.6 Accountability, Momentum, Reflection | Rename to **Reflect**; includes daily reflection + weekly view | "Reflect" is warmer and covers both cadences. |
| Settings | §3.13 Settings + §3.8 Account | Keep as **Settings**, with an Account section | Ten nav items is too many; account and notification settings are configuration, not destinations. |
| — | §3.9 Idea Inbox | **Add "Inbox"** as secondary nav | Required by the SRS and essential to protecting focus from new ideas. |
| — | §3.11 Calendar Export | **Add "Calendar"** as secondary nav | Required by the SRS; low-frequency, so secondary. |
| — | §3.8 Accounts | **Inside Settings** | Login/registration remain standalone auth screens before the app shell. |

**Result:** five primary destinations, three secondary, settings in the footer. The SRS capability set is preserved; only the grouping changes.

### Navigation inventory and milestone availability

| Destination | Route | Milestone | M1 state |
|---|---|---|---|
| Today | `/` | M1 (simplified) → M2 (plan) | Functional |
| Overview | `/overview` | M2 (basic) → M4 (past activity) | Disabled + "Coming soon" |
| Daily Plan history | `/plan/:date` | M2 | Disabled + "Coming soon" |
| Projects | `/projects` | M1 | Functional |
| Project detail | `/projects/:projectId` | M1 | Functional |
| Tasks | `/tasks` | M1 | Functional |
| Focus | `/focus` | M4 | Disabled + "Coming soon" |
| Reflect | `/reflect` | M4 | Disabled + "Coming soon" |
| Inbox | `/inbox` | M3 | Disabled + "Coming soon" |
| Calendar | `/calendar` | M5 | Disabled + "Coming soon" |
| Settings | `/settings` | M3 (account) / M5 (notifications) | Disabled + "Coming soon" |
| Auth screens | `/login`, `/register` | M3 | Not present |

Rules:

- Unimplemented destinations are visibly disabled with a short "Coming soon" label. They must never look functional.
- There is no AI destination. AI actions appear inline where they are useful (M6).
- No command palette in the initial release; revisit in M7 only if real use asks for it.

---

## 2. Navigation architecture

### 2.1 Desktop (≥ 1024 px)

A fixed left sidebar, 232 px wide, on the warm canvas. Content column max 1040 px.

```
┌──────────────────────┬────────────────────────────────────────────┐
│  ◉ ATLAS             │  Page title                    [ + New ]   │
│                      │                                            │
│  Today               │                                            │
│  Projects            │   Content                                  │
│  Tasks               │                                            │
│  Focus               │                                            │
│  Reflect             │                                            │
│  ─────────────       │                                            │
│  Inbox               │                                            │
│  Calendar            │                                            │
│                      │                                            │
│  ⚙ Settings          │                                            │
│  ○ Account menu      │                                            │
└──────────────────────┴────────────────────────────────────────────┘
```

- Active item: sage-tinted pill, ink text, 2 px left indicator.
- Disabled items: 40% opacity, cursor not allowed, tooltip "Coming in a later milestone".
- Sidebar footer holds Settings and the account menu (current email, log out, export).
- The sidebar never scrolls with content; only the content column scrolls.

### 2.2 Tablet (768–1023 px)

- Sidebar collapses to a 72 px icon rail with tooltips and accessible labels.
- Content padding drops to 24 px.
- Task detail remains a right-side panel but narrower.

### 2.3 Mobile (< 768 px)

- Top bar: page title + contextual primary action.
- Bottom tab bar, five items: **Today, Projects, Tasks, Focus, More**.
- "More" opens a bottom sheet: Reflect, Inbox, Calendar, Settings, Account.
- Floating focus timer sits 12 px above the tab bar; tapping expands to the Focus page.
- Safe-area insets respected; no horizontal scrolling.

### 2.4 Global actions

| Action | Desktop | Mobile |
|---|---|---|
| New task | `+ New` button → menu | `+` in top bar → sheet |
| New project | Same menu | Same sheet |
| Capture idea (M3) | Same menu | Same sheet |
| Start focus from a task | Row action "Focus" | Row action |
| Quick add task inline | Always visible under list header | Sticky bar above tabs |

Keyboard (desktop, optional but recommended): `n` opens new task, `Esc` closes panels, `Enter` submits forms, `Tab` order follows visual order. No hidden shortcut-only features.

### 2.5 Route map

```
/                       Today
/overview               Overview (past activity and portfolio summary)
/projects               Projects list
/projects/:id           Project detail
/tasks                  Global tasks
/tasks?task=:id         Task detail panel (deep-linkable)
/plan/:date             Daily plan history (today = embedded in /)
/focus                  Focus workspace
/focus/:sessionId       Active or completed session
/reflect                Daily reflection + weekly view
/reflect/:date          Historical reflection (read-only if past)
/inbox                  Idea inbox
/calendar               Calendar export
/settings               Settings root
/settings/account       Account section
/login, /register       Auth (M3, outside shell)
```

---

## 3. Page descriptions

Each page below lists: purpose contribution, layout, components, primary action, and its later-milestone states.

### 3.1 Today (`/`)

**Contribution to ATLAS:** Answers "what deserves my attention right now?" in under ten seconds, then gets out of the way. It converts an overwhelming backlog into one MIT and a short, realistic list.

**Layout (M2 complete)**

```
[ Today | Overview ]                                Fri, Dec 11
Good morning, Sam.
One thing that matters today
┌──────────────────────────────────────────────────────┐
│ ◉ Ship the project settings page                     │
│   45 min · Active project                            │
│                              [ Start focus ]         │
└──────────────────────────────────────────────────────┘

Today's plan                         3 tasks · 2h 05m
[capacity bar]
  ○ Fix login redirect            25m   [⋯]
  ○ Write empty states            45m   [⋯]
  ○ Review migration              55m   [⋯]
  + Add from tasks

Needs attention                                       5
  ⚠ Overdue · Update deployment notes       2 days ago
  ⚠ Due today · Review migration

Active projects                            2 of 3
  Website refresh            6/9 tasks   ▓▓▓▓▓░░░
  Career portfolio           2/7 tasks   ▓▓░░░░░░

Momentum (opt-in)              12-day streak · 2 freezes
```

**Components**

- Segmented control: **Today · Overview**. Both are deep-linkable, so the browser back button and bookmarks work.
- Greeting + date (date is not a heading; small and muted).
- MIT card: one per day, apricot accent edge, task title, estimate, project chip, "Start focus".
- Today's plan list: checkbox, title, planned minutes, overflow menu.
- Capacity bar: thin, sage under capacity, amber over; text total beside it.
- Attention list: max 5 rows, overdue first, then due today. "View all" link.
- Active projects strip: max 3, title + completed/total + thin progress bar.
- Momentum strip (opt-in only): current streak number and freeze bank, e.g. "12-day streak · 2 freezes", plus today's state (Kept / Rest day / Freeze used). Private to the account: no sharing, no countdown, no red reset.
- Active focus pill when a session is running.
- Inline plan entry point: "Plan today" when no plan exists.

**Primary action:** Start the MIT, or create today's plan if none exists.

**Deliberately absent:** charts, weekly graph, notification feed, AI chat, multiple metric cards.

**M1 simplified state:** greeting, quick create, attention tasks, active projects, progress. No MIT/plan/capacity until M2; show a quiet "Daily planning arrives in the next milestone" placeholder only if needed.

**Streak rules reflected in the UI:** the number is encouraging, never coercive. It sits at the bottom of the page, not at the top. A rest day or freeze keeps it intact quietly. After a miss it reads "Streak restarted today" in neutral text, never "You lost your streak" and never with a countdown.

---

### 3.1.1 Overview (`/overview`)

**Contribution to ATLAS:** Answers "how has it been going?" — the summary half of the old dashboard. It gives the user evidence for adjusting plans without becoming an analytics product.

Reached from the Today segmented control; no separate sidebar item.

**Layout**

```
[ Today | Overview ]                              Last 30 days ▾

Momentum                                   12-day streak
● ● ● ○ ● ● ● ◌ ● ● ● ●            2 freezes banked
Dec 1                         Dec 14

This week
  MITs kept              4 of 5
  Tasks completed        17
  Focus time             6h 40m
  Plan follow-through    82%

Focus time by project
  Website refresh        ▓▓▓▓▓▓░░   4h 20m
  Career portfolio       ▓▓░░░░░░   1h 15m

Recent plans
  Dec 13 · 3 tasks · MIT done · 2h 05m        →
  Dec 12 · rest day                            →
  Dec 11 · 4 tasks · freeze applied            →
```

**Components**

- Period switcher: 7 / 30 / 90 days. No custom range.
- Momentum strip: 14 or 30 day dots (kept / rest / freeze / missed), streak number, freeze bank. Dots are a private calendar, not a leaderboard.
- Four plain stats: MITs kept, tasks completed, focus time, plan follow-through.
- Focus time by project: max four thin horizontal bars with minute labels. No donuts, no line charts, no comparisons.
- Recent plans list: date, task count, MIT state, planned minutes; links to `/plan/:date`.
- Recurring obstacles (M4): two or three deterministic sentences from reflections.

**Primary action:** Open a past plan or adjust the next plan based on the pattern.

**Deliberately absent:** heatmaps, goal rings, percentage gauges, weekly line charts, social comparison, "productivity score".

**Why this is not an excessive dashboard:** it is one scrollable summary reached on demand, it shows four numbers and one bar list, and every element links back to a decision.

---

### 3.2 Projects (`/projects`)

**Contribution:** Holds outcomes, not chores. Makes the portfolio visible so the user can see whether they are spread too thin — without scolding.

**Layout**

- Header: "Projects" + count, `New project` primary button.
- Filter chips: All · Active · Planned · On Hold · Completed · Archived; priority filter in a secondary menu.
- Sort: recently updated (default), target date, priority.
- List rows (not a grid by default):

```
Website refresh                         Active · High
Redesign the marketing site        6/9 tasks · target Jan 20
Next: Fix the hero layout                        [⋯]
──────────────────────────────────────────────────────
Career portfolio                       Planned · Medium
Collect three case studies         0/4 tasks · no target
```

- Guard banner appears above the list when the active limit is reached: "You have 3 active projects — your limit. Finish, pause, or park one before starting another."

**Components:** page header, filter chips, project row, status pill, priority dot + label, progress text + bar, kebab menu (edit, archive, delete), empty state, guard banner.

**Primary action:** Open the project that needs movement; secondary: new project.

**Why no grid:** grids optimize browsing; this product optimizes decision-making. A list shows status, progress, and next task in one scan.

---

### 3.3 Project detail (`/projects/:id`)

**Contribution:** Provides context and the next physical action inside a commitment. Prevents "project fog" — opening a project and not knowing what to do.

**Layout**

```
← Projects
Website refresh                          Active · High
Redesign the marketing site.
Jan 6 → Jan 20                    6 of 9 tasks complete
[ Edit ]  [ ⋯ Archive / Delete ]

Tasks
  ○ Fix the hero layout                  45m · due today
      ○ Replace image                     20m
      ○ Check mobile spacing              15m
  ○ Rewrite pricing copy                 30m
  ✓ Update meta tags                     done
  + Add task
```

**Components:** back link, title, status/priority pills, description, dates, progress, action buttons, task list with one-level indentation, inline add, completed section collapsed by default, delete confirmation dialog.

**Delete dialog copy:** "Delete this project? Its 9 tasks will become standalone tasks. Nothing else is deleted." Buttons: Cancel / Delete project (danger).

**Rules reflected in UI:** parent completion is manual; parent estimate is sum of children when children exist; subtasks cannot nest further (the "Add subtask" action is absent on a subtask row).

---

### 3.4 Tasks (`/tasks`)

**Contribution:** The capture and clearing surface. Anything not yet committed to a day lives here, grouped by urgency so the user does not have to build a mental model.

**Layout**

- Header: "Tasks" + count, `New task`.
- Search field (substring, local).
- Filter chips: All · Overdue · Today · Next 7 days · No date · Completed. Secondary: status, priority, project.
- Sort menu: due date (default), priority, created.
- Grouped list:

```
Overdue
  ○ Update deployment notes      Website · 2 days ago    High
Today
  ○ Fix the hero layout          Website · 45m           Medium
Next 7 days
  ○ Write empty states           — · Dec 14              Low
No date
  ○ Read SQLAlchemy docs         —                       —
Completed (4)                                                        ⌄
```

- Row: round checkbox, title, project chip, due text, estimate, priority dot + label, kebab.
- Subtask rows: one indent level, parent shows "2/4" progress text.
- Task detail opens as a 400 px right panel on desktop, full page on mobile. URL deep-links to it.
- Quick add: input at the top of the list; Enter saves, `Esc` cancels; project defaults to the active filter's project.

**Components:** filter chips, search, sort menu, task row, status control (Todo/In Progress/Completed), detail panel, inline validation, bulk-free by design (no multi-select in M1).

**Primary action:** Complete or schedule the next task.

---

### 3.5 Daily Plan (`/plan/:date`)

**Contribution:** Turns a backlog into a promise the day can keep. It is where the workload guard and MIT rule become visible.

**When today:** embedded at the top of Today, with the same controls.  
**When another date:** standalone page reached from the date strip or from **Overview → Recent plans**. Past dates are read-only.

**Layout**

- Date strip: previous / today / next, plus a date picker and a "Past plans" link to Overview.
- Capacity: "Planned 2h 05m of 3h" + bar; over-capacity uses amber, never red.
- MIT slot: exactly one; choosing another moves the badge, never duplicates.
- Selected tasks: title, planned minutes (editable), project, remove.
- "Add from tasks" picker: searchable list, grouped by project, shows estimates.
- Carry-forward prompt: "3 tasks from yesterday are unfinished. Carry them forward?" with "Review" and "Not today".
- Read-only banner on past dates: "This plan is history. Carry-forward creates a new plan."

**Components:** date strip, capacity meter, MIT card, plan item rows, task picker dialog, carry-forward banner, soft warning banner.

**Copy for over-capacity:** "That's 40 minutes over your usual day. You can still save it — trimming one task might feel better." Actions: Keep plan / Trim.

---

### 3.6 Focus (`/focus`)

**Contribution:** Removes the app so the task can happen. It is the only screen allowed to be nearly empty.

**Idle layout**

```
What are you working on?
[ Select a task ▾ ]

How long?
[ 15 ] [ 25 ] [ 45 ] [ 60 ] [ Custom ]

[ Start focus ]
```

**Running layout**

- Centered, max-width 560 px.
- Task title (display type), project + estimate (muted).
- Timer: 56–64 px, tabular numerals.
- Buttons: Pause / Finish; secondary: "I got distracted" (increments interruptions and shows a 20-second note field).
- One quiet line: "You can leave this page. The timer follows you."

**Summary layout**

- Planned vs actual duration, pauses, interruptions.
- Optional note.
- "Mark task complete" (never automatic).
- "Back to today".

**Floating timer:** compact pill bottom-right desktop / above tabs mobile: `◉ 24:13 · Project settings  [⏸]`. Expands to Focus. Never modal, never steals focus.

**Rules reflected:** no fixed Pomodoro enforcement; server-persisted session survives refresh; actual duration excludes pauses.

---

### 3.7 Reflect (`/reflect`)

**Contribution:** Closes the loop: what happened, what got in the way, what to adjust. Builds self-knowledge without judgment.

**Layout**

- Tabs: **Today** · **This week**.
- Today:
  - "What moved forward?" (textarea, prefilled with completed tasks as read-only chips).
  - "What got in the way?" (blockers).
  - "What pulled your attention?" (distractions).
  - "What's still open?" (unfinished tasks, with "carry to tomorrow").
  - Momentum row if enabled: "Today counts as kept / Rest day" + a small "Declare rest day" action.
  - Save.
- This week:
  - Four plain counts: planned days, MITs completed, focus minutes, tasks completed.
  - Recurring obstacles list (deterministic, from reflections).
  - One calm sentence, e.g. "Wednesday afternoons are your most interrupted time."
  - No line charts. Optional single stacked bar for the week if it earns its place.

**Tone:** past tense, specific, never "you failed". If a day was missed: "Yesterday was missed. A freeze covered it — nothing to fix."

---

### 3.8 Inbox (`/inbox`) — M3

**Contribution:** Protects current commitments from shiny new ideas. Capture is instant; promotion is deliberate.

**Layout**

- One-line capture input at top: "A new idea…" + Add.
- Idea list: title, optional note preview, created date, actions: Promote, Park, Discard.
- Promote opens a prefilled project dialog (title, status default Planned) and links the idea.
- Discarded ideas stay visible in a collapsed "Discarded" group until purged.
- Empty state: "Nothing parked. When an idea shows up mid-task, drop it here instead of chasing it."

**Primary action:** Capture. No filters, no tags, no folders.

---

### 3.9 Calendar (`/calendar`) — M5

**Contribution:** Extends the user's memory beyond the app. Visibility, not synchronization.

**Layout**

- "Next 7 days" list of due and planned items (read-only), grouped by day.
- Export card: `Download .ics` button.
- Feed card: tokenized URL (masked by default, Reveal / Copy), "Rotate token" with confirmation.
- Include toggles: due dates, planned days.
- Short instructions for Google/Apple Calendar; note that updates can take time.
- Security note: "Anyone with this link can see your calendar. Rotate it if it leaks."

No month grid, no drag-and-drop, no two-way sync.

---

### 3.10 Settings (`/settings`)

**Contribution:** Gives control without turning configuration into a second product.

**Sections**

1. **Planning** — daily capacity (minutes), active-project limit (default 3).
2. **Momentum** — off by default; enable/disable; explanation of freezes and rest days; "Disabling keeps your history."
3. **Notifications** (M5) — channel (ntfy/Telegram), destination, quiet hours, daily cap, test send.
4. **Calendar** (M5) — feed token, rotate, revoke.
5. **Account** (M3) — email, change password, export data (JSON/CSV), delete account.
6. **About** — version, links to docs.

Use left sub-nav on desktop, stacked cards on mobile. Destructive actions are separated and confirmed.

---

## 4. User flows

### Flow A — First run (M1)

1. App opens on Today with a warm, empty state: "Let's give the day a shape. Start with one project."
2. Primary action: Create project.
3. Project form opens; title required; status defaults to Planned; save.
4. Project detail opens with an empty task list and inline add.
5. User adds a task, optionally sets due date, priority, estimate.
6. Task appears in the project and in Tasks.
7. User completes the task → soft check, quiet toast "Done." No confetti.
8. Today updates its attention list and progress.

Edge cases: no projects → Today shows only the empty state and quick create; project creation failure preserves input with an inline error.

### Flow B — Create a project at the active limit (M2)

1. New project → status set to Active.
2. Guard panel appears before submit: "You already have 3 active projects."
3. Options: Archive a project · Set one On Hold · Park this as an idea · Cancel.
4. Choosing an option opens the relevant control without losing the form.
5. Once resolved, Create is enabled and the project is saved.

The guard never blocks edits, completion, or deletion of existing work.

### Flow C — Capture a task

1. Global `+ New` → Task (or inline add inside a project).
2. Title required; project optional (standalone allowed).
3. Optional: due date, priority, estimate, parent task (one level only).
4. Save → row appears with optimistic state; failure rolls back and restores the form.
5. If a project is selected, the task is visible in both project detail and global Tasks.

### Flow D — Plan the day (M2)

1. Today shows "Plan today" when no plan exists.
2. User picks tasks from the picker; planned minutes default to estimates.
3. User marks exactly one MIT; choosing a second moves the badge.
4. Capacity bar updates live; over-capacity shows a soft warning with Keep / Trim.
5. Save → Today shows the MIT card and plan list.
6. Tomorrow, unfinished items trigger a carry-forward prompt. Carry-forward creates new items; yesterday remains read-only.

### Flow E — Focus session (M4)

1. From Today, a task row, or Focus → select task → choose duration → Start.
2. Session persists server-side; the floating pill appears immediately.
3. User navigates anywhere; the pill remains.
4. Pause/resume; "I got distracted" records an interruption without stopping the timer.
5. Finish → summary (planned vs actual, pauses, interruptions) → optional note → optional complete task.
6. Refresh mid-session → Focus restores the active session with correct elapsed time.

### Flow F — Daily reflection (M4)

1. Reflect → Today tab, prefilled with completed tasks.
2. User answers blockers/distractions, carries unfinished work.
3. If momentum is on, the day is marked kept by MIT, rest day, or freeze.
4. Save → confirmation, weekly view updates.
5. Past reflections open read-only.

### Flow G — Capture and promote an idea (M3)

1. Global `+` → Capture idea; type title; Enter.
2. Toast: "Parked." App returns to the previous screen.
3. Later, Inbox → Promote → prefilled project form → create.
4. Idea shows "Promoted" and links to the project.

### Flow H — Export data (M3)

1. Settings → Account → Export.
2. Choose JSON bundle or per-entity CSV.
3. Download starts; filename includes date and schema version.
4. Error state offers retry; no partial silent failures.

### Flow I — Delete a project

1. Kebab → Delete.
2. Dialog states the consequence: tasks become standalone.
3. Confirm → optimistic removal, toast with Undo (10 seconds).
4. Undo restores the project and its task associations.

### Flow J — Review past activity (M2/M4)

1. Today → segmented control → Overview.
2. Choose 7 / 30 / 90 days.
3. Read the streak number, freeze bank, four stats, focus bars, and recurring obstacles.
4. Open a recent plan → `/plan/:date` read-only view.
5. Return to Today and adjust today's plan if the pattern suggests it.

Edge case: no history → Overview shows one calm empty state and a "Plan today" action, never zero-filled charts.

---

## 5. Design system

### 5.1 Principles

1. **One accent, many neutrals.** Sage carries action; apricot carries today's MIT; everything else is warm gray.
2. **Borders before shadows.** Calm surfaces, not floating cards.
3. **One primary button per view.**
4. **Status is never color alone.** Dot + text label, always.
5. **Motion explains, never entertains.**
6. **Empty space is a feature.** Do not fill it with tips, banners, or promotions.

### 5.2 Brand marks and illustration

- Logo: a small abstract compass/star glyph beside the wordmark "ATLAS". One color (ink), 20 px.
- Empty-state illustrations: single-weight (1.5 px) line drawings, 64–96 px, sage/apricot. Motifs: a sprout, a folded map, a small flag, a mug, a paper plane. Maximum one per screen.
- No emoji as functional icons, no mascot, no gamified badges.

### 5.3 Iconography

- 20 px line icons, 1.75 px stroke, round caps.
- Use inline SVG (a small local set) rather than adding a UI library.
- Icons always paired with text in navigation; icon-only buttons require `aria-label` and a tooltip.

---

## 6. Typography

### 6.1 Families

| Role | Family | Fallback | Notes |
|---|---|---|---|
| Display / page titles | **Fraunces** (variable, low `SOFT`, low `WONK`) | Georgia, serif | Warm, slightly cute, still serious |
| UI + body | **Inter** (variable) | system-ui, Segoe UI, sans-serif | Excellent at small sizes |
| Timer numerals | **Inter**, tabular figures | same | Stable width, no jitter |

Both are free and self-hostable, and **approved for ATLAS** (owner decision, 2026-12-14). Self-host through the build pipeline; do not load them from a third-party CDN in production (privacy and cold-start cost). Ship the fallback stack first so the app is readable before the font assets land.

### 6.2 Scale

| Token | Size / line-height | Weight | Use |
|---|---|---|---|
| `display` | 32 / 40 | 600 | Focus task title, auth headlines |
| `h1` | 28 / 36 | 600 | Page titles |
| `h2` | 22 / 30 | 600 | Section titles |
| `h3` | 18 / 26 | 600 | Card titles |
| `body` | 16 / 26 | 400 | Default text |
| `body-sm` | 14 / 22 | 400 | Rows, secondary text |
| `caption` | 12 / 18 | 500 | Metadata, timestamps |
| `overline` | 11 / 16 | 600 | Group labels, uppercase, `0.08em` |
| `timer` | 56 / 64 | 600 | Desktop focus timer (40 / 48 mobile) |

Rules: maximum three weights per screen; sentence case everywhere except overlines; no all-caps buttons; line length 60–72 characters for prose; tabular numerals for durations and dates in lists.

---

## 7. Color palette

### 7.1 Core tokens

| Token | Hex | Use |
|---|---|---|
| `canvas` | `#F7F4EE` | App background (warm oat) |
| `surface` | `#FFFFFF` | Cards, panels |
| `surface-soft` | `#FCFAF6` | Alternate rows, subtle sections |
| `border` | `#E6DFD4` | Default borders |
| `border-strong` | `#D6CCBD` | Hover, focused inputs |
| `ink` | `#26221E` | Primary text |
| `ink-muted` | `#6B645C` | Secondary text |
| `ink-faint` | `#9A938A` | Placeholders, disabled text |
| `accent` | `#4E6B57` | Primary actions, active nav |
| `accent-hover` | `#415A49` | Hover/pressed |
| `accent-soft` | `#E8EFE6` | Active nav background, tags |
| `warm` | `#A65B33` | MIT highlight text/icon |
| `warm-soft` | `#F9EBE1` | MIT card tint |
| `warm-line` | `#E9A178` | Decorative accents only |

### 7.2 Semantic

| Token | Hex | Use |
|---|---|---|
| `success` | `#3F6B50` | Completed, saved |
| `success-soft` | `#E4EFE7` | Completed pill background |
| `warning` | `#8A6414` | Over-capacity, on hold |
| `warning-soft` | `#F7EEDC` | Warning pill background |
| `danger` | `#A94A42` | Destructive actions, errors |
| `danger-soft` | `#F8E7E4` | Error banner background |
| `info` | `#4A6E8A` | Neutral informational notes |
| `focus-ring` | `#4E6B57` | 2 px ring, 2 px offset |

### 7.3 Status mapping

| Status | Text | Background |
|---|---|---|
| Planned | `#6C6A93` | `#EFEFF7` |
| Active | `#4E6B57` | `#E8EFE6` |
| On Hold | `#8A6414` | `#F7EEDC` |
| Completed | `#3F6B50` | `#E4EFE7` |
| Archived | `#6B645C` | `#EFEBE4` |
| Todo | `#6B645C` | `#F1EDE6` |
| In Progress | `#A65B33` | `#F9EBE1` |

Priority uses a small dot plus a text label: Low `#A8A199`, Medium `#C98A3E`, High `#B4544A`.

### 7.4 Contrast and usage rules

- Body text meets 4.5:1; large text and UI borders meet 3:1.
- `ink-faint` is never used for essential information.
- Overdue is shown with a warning dot and the words "2 days ago", not a red row.
- Danger red is reserved for destructive actions and errors, not for missed work.
- Dark mode is deferred to M7; tokens are structured so a theme can be added without redesign.

---

## 8. Spacing and layout

### 8.1 Spacing scale (4 px base)

`4, 8, 12, 16, 24, 32, 48, 64`

| Context | Value |
|---|---|
| Icon-to-label | 8 |
| Inline form gap | 12 |
| Card padding | 20 (mobile 16) |
| Stack rhythm between fields | 16 |
| Section gap | 32 |
| Page top padding | 32 desktop / 20 mobile |
| Page side padding | 32 desktop / 20 mobile / 16 small mobile |

### 8.2 Layout

- 12-column grid above 1024 px, 24 px gutter.
- Content max-width 1040 px; prose max-width 68ch; task list max-width 880 px.
- Sidebar 232 px; collapsed rail 72 px.
- Cards: radius 14; controls: 10; modals: 20; pills: full.
- Elevation: `0 1px 2px rgba(38,34,30,.06)` for sticky headers only; `0 8px 24px rgba(38,34,30,.08)` for popovers and modals. No layered shadow stacks.
- Dividers: 1 px `border`; use spacing before adding another line.
- One primary action per view; secondary actions are outline or ghost; tertiary in overflow menus.

### 8.3 Component sizing

- Buttons: 40 px default, 44 px on mobile; 10 px radius; 16 px horizontal padding.
- Inputs: 42 px; label above; helper text below; error replaces helper, not both.
- Checkbox: 20 px, 6 px radius; completed row title gets muted color and strikethrough only in the Completed group.
- List rows: 56–64 px; full-row click target; kebab always reachable by keyboard.

---

## 9. Responsive behavior

| Area | Desktop ≥1024 | Tablet 768–1023 | Mobile <768 |
|---|---|---|---|
| Navigation | Full sidebar | Icon rail | Bottom tabs + More sheet |
| Page header | Title left, actions right | Same | Title + icon action |
| Today | MIT + plan + attention in one column; projects strip | One column | Stacked; projects collapsed after 2 |
| Overview | Stats in two columns; bars full width | One column | Stacked; period switcher stays visible |
| Projects | List rows | List rows | Card rows; filters in a sheet |
| Tasks | List + right detail panel | List + narrow panel | Full-page detail; sticky quick add |
| Project detail | Two-column header + tasks | Stacked header | Stacked; actions in kebab |
| Focus | Centered 560 px | Centered | Full width; timer 40 px |
| Reflect | Two tabs, 68ch prose | Two tabs | Tabs; full-width fields |
| Settings | Sub-nav + panel | Sub-nav + panel | Stacked cards |
| Timer pill | Bottom right | Bottom right | Above tab bar |
| Tables | Table/list | List | Stacked rows |

Rules: never hide a required action behind hover on touch; filters always reachable; dialogs become bottom sheets under 640 px; no horizontal scroll at 320 px.

---

## 10. Loading, empty, and error states

### 10.1 Loading

- Render the page shell and heading immediately; show skeletons for content only.
- Delay skeletons by 150 ms to avoid flicker on fast responses.
- Skeletons mirror the final layout (row shapes, not generic bars).
- Optimistic updates for status toggles and checkbox completion; roll back on failure.
- No full-page spinners, no blocking overlays.

### 10.2 Empty states

Each has one sentence, one action, and at most one small illustration.

| Screen | Copy | Action |
|---|---|---|
| Today (no projects) | "Let's give the day a shape. Start with one project." | Create project |
| Today (no plan) | "Nothing planned yet. Pick one thing that matters." | Plan today |
| Overview (no history) | "A few planned days and this page starts to mean something." | Plan today |
| Projects | "No projects yet. A project is just an outcome with a name." | New project |
| Project tasks | "This project is empty. What's the first small step?" | Add task |
| Tasks | "Nothing waiting. Add a task when something comes up." | New task |
| Inbox | "Nothing parked. Drop ideas here instead of chasing them." | Focus input |
| Reflect | "Nothing to reflect on yet. Today's notes will show up here." | Back to Today |
| Focus | "Pick a task and give it a quiet block of time." | Select task |
| Search results | "No matches for '…'. Try a shorter word." | Clear search |

### 10.3 Error states

- **Inline, near the cause.** Never a full-screen error page for a failed field.
- **Preserve input.** A failed save keeps everything typed.
- **Plain language + recovery.** "That didn't save. Your text is still here — try again." with a Retry button.
- **Field errors (422):** message under the field, border in `danger`, `aria-invalid`, focus moved to the first invalid field.
- **Not found (404):** "This project may have been deleted." + Back to projects. Do not leak another account's existence (M3).
- **Unauthorized (401):** redirect to login with a return path (M3); no private data cached.
- **Network/offline:** slim banner "You're offline. Changes will wait." Disable submit until reconnected.
- **Server error (500):** "Something went wrong on our side. Nothing was changed." + Retry + reference ID (not a stack trace).
- **Guard errors:** explain the limit and the three resolutions inline; never dead-end the form.
- **Toasts:** one at a time, 4 seconds, one optional action (Undo). Bottom-center desktop; above tab bar mobile.

### 10.4 Success and completion

- Quiet toast ("Saved.", "Done.") at most.
- Completing a task: checkbox fills, title mutes, row settles; no sound, no confetti.
- Optional one-line encouragement only after a meaningful streak of real work, never after every click.

---

## 11. How each screen serves the purpose

| Screen | Core question answered | ATLAS principle served |
|---|---|---|
| Today | What matters now? | Action over planning; clarity over complexity |
| Overview | How has it been going? | Reflection and honest adjustment |
| Projects | What am I committed to? | Realistic productivity; portfolio honesty |
| Project detail | What is the next step here? | Action over planning |
| Tasks | What is left, and what's next? | Clarity; capture without friction |
| Daily Plan | Can today actually hold this? | Realistic productivity; user control |
| Focus | Just this task, nothing else. | Minimal distractions |
| Reflect | What helped, what got in the way? | Accountability without punishment |
| Inbox | Where do new ideas wait? | Protect current commitments |
| Calendar | What does my week look like outside the app? | Visibility, not surveillance |
| Settings | How do I want this to work? | User control |

Together they form one loop: **capture → commit → focus → reflect → adjust**. No screen exists to display data for its own sake.

---

## 12. Implementation guardrails

- No UI framework or CSS-in-JS library. Plain CSS with custom properties, following existing conventions.
- No state-management library until local state demonstrably fails.
- No icon package: inline SVG set, 20 px, 1.75 stroke.
- Typography is approved: Fraunces + Inter, self-hosted. Fallback stack must look acceptable before font assets land.
- No dark mode, command palette, charts, or animation library in the initial release.
- Every page must ship its empty, loading, and error state with the happy path.
- Unimplemented routes remain disabled and labeled; never fake functionality.
- Accessibility is part of "done": visible focus, labels, 44 px touch targets, reduced-motion support, and status conveyed by text as well as color.
- Respect `prefers-reduced-motion`; all transitions 120–180 ms, ease-out, no bounce.

---

## 13. Confirmed decisions and remaining open items

**Confirmed 2026-12-14**

1. **Today consolidation:** Dashboard and Daily Plan merge into Today, with a Today / Overview switch. Daily-plan history stays at `/plan/:date`; past-activity summaries live in Overview.
2. **Momentum visibility:** a visible, private streak number is required, alongside the freeze bank. It is never public, never punitive, and never paired with a countdown.
3. **Reflect naming:** "Reflect" is the nav label for daily reflection + weekly review.
4. **Accent:** sage is the action color; apricot is reserved for the MIT.
5. **Fonts:** Fraunces for display, Inter for UI, self-hosted.

**Still open**

1. Which four stats Overview shows first. The proposal is MITs kept, tasks completed, focus time, plan follow-through.
2. Whether Overview's default period is 7 or 30 days.
3. Whether the 14-day or 30-day momentum dot strip is the default.

---

*End of design specification.*
