# Unified Brain

A local-first shared memory system that enables multiple AI coding agents to collaborate across sessions.

---

## Key Architecture Design

- **Hybrid Persistence**: Structured data is persisted as plain, git-friendly JSON collections in `.unified_brain/store/` (tracked by Git). A local SQLite database `memory.db` is maintained for rapid relational query support and transactional safety but is completely gitignored to avoid binary merge conflicts.
- **On-the-fly Reconstruction**: If the database file is deleted or absent (e.g. fresh git clone), the system dynamically rebuilds the SQLite database from the JSON store files upon startup.
- **Brain API Layer**: Caller logic interacts strictly with the `Brain` API class. Storage is treated as an implementation detail.
- **Event Log Timeline**: Every mutation logs an event record, establishing a full lineage of agent work.
- **Active Project Discovery**: The `ACTIVE_PROJECT` file at the root stores the active project ID, allowing agents to discover the active workspace automatically.
- **Agent Boot Protocol**: The `boot` command compiles an AI-optimized startup context briefing, resolving task priorities and architectural context.

---

## Directory Structure

```
~/UnifiedBrain/
├── ACTIVE_PROJECT             # Contains currently active project ID/name
├── .unified_brain/            # Internal memory folder
│   ├── store/                 # JSON file store (Git-tracked source of truth)
│   │   ├── project.json
│   │   ├── sessions.json
│   │   ├── tasks.json
│   │   ├── decisions.json
│   │   └── events.json
│   ├── memory.db              # SQLite Database (Gitignored local cache)
│   ├── status.json            # Machine-readable compiled status
│   └── status.md              # Human/Agent-readable markdown status
├── brain.py                   # Command-line interface & Git integration helper
├── core/                      # Core implementation packages
│   ├── __init__.py
│   ├── api.py                 # Brain API abstraction layer (extended for boot)
│   ├── storage.py             # SQLite + JSON sync storage engine
│   ├── models.py              # Data models and schemas
│   └── compiler.py            # Status Markdown and JSON compiler
├── tests/                     # Unit test suite (extended for boot/discovery)
│   └── test_brain.py
└── README.md                  # Project documentation
```

---

## CLI Usage Guide

### 1. Initialize Project Memory
```bash
python3 brain.py init --name "My Project" --desc "Project details" --goal "Build MVP"
```
*Effect*: Creates `.unified_brain/`, configures `.gitignore`, creates project metadata, and auto-sets the active project inside `ACTIVE_PROJECT`.

### 2. Active Project Discovery (v0.2)
```bash
# Get active project ID
python3 brain.py project active

# Set active project ID manually
python3 brain.py project set-active PRJ-XXXXXX
```

### 3. Agent Boot Protocol Briefing (v0.2)
Generates an AI-optimized, high-density startup context briefing for subsequent agents:
```bash
python3 brain.py boot
```

### 4. Start Agent Session
```bash
python3 brain.py start --agent "Claude" --goal "Implement Auth Router"
```
*Effect*: Starts a session, creates an event log, and sets the active session context.

### 5. Add & Manage Tasks
```bash
# Add a task
python3 brain.py task add --title "Create database models" --desc "Define sqlite tables" --id TSK-001

# List all tasks
python3 brain.py task list

# Update task status / Assignee
python3 brain.py task update --id TSK-001 --status in_progress --agent "Claude"
python3 brain.py task update --id TSK-001 --status completed --agent "Claude"
```

### 6. Record Architectural Decisions (ADRs)
```bash
python3 brain.py decision --title "Use Python Stdlib Only" --context "Need zero dependencies" --decision "Use standard sqlite3 and json packages" --consequences "Saves dependency installations"
```

### 7. Check Project Status
Print a clean markdown status overview:
```bash
python3 brain.py status
```

### 8. End Agent Session
```bash
python3 brain.py end --status success --summary "Finished database models and completed tasks"
```
*Effect*: Marks session ended, compiles status, and outputs a suggested Git commit command.

### 9. Commit Changes to Git
```bash
python3 brain.py commit -m "feat(Claude): Finished database models"
```
*Effect*: Stages files, commits them, and links the resulting Git commit hash back to the completed session record.

---

## Task Prioritization Rules (Boot Protocol)
When recommending the next action, `boot` prioritizes tasks in the following order:
1. **Blocked Tasks**: Resolve blocker on task `{id}: {title}`.
2. **In-Progress Tasks**: Continue working on task `{id}: {title}`.
3. **Oldest Todo Task**: Start working on task `{id}: {title}` (sorted by created timestamp ascending).
4. **Planning Fallback**: If all tasks are completed, recommends defining new tasks.
5. **Empty State Fallback**: If no tasks exist, recommends creating the first tasks.

---

## Local Web UI

The first UI is a local React control panel built with Vite, TypeScript, and Tailwind CSS.

### Run the UI

```bash
npm install
npm run dev
```

Open:

```text
http://127.0.0.1:5173/
```

### Build the UI

```bash
npm run build
npm run preview
```

### UI Architecture

- The browser app lives in `src/`.
- The local API bridge lives in `ui/brain_adapter.py`.
- Vite middleware in `vite.config.ts` exposes `/api/*` during `dev` and `preview`.
- The adapter imports `core.api.Brain` directly and delegates project switching, task creation, task status updates, boot context generation, and task context generation to the existing Brain API.
- React stores only view state such as selected task, loading states, and current viewer output. JSON files, SQLite cache, event logging, and status compilation remain backend-owned.

---

## Running Automated Tests

Run the unit tests locally with:
```bash
python3 -m unittest discover -s tests
```
