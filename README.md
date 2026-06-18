# Unified Brain

A local-first shared memory system that enables multiple AI coding agents to collaborate across sessions.

---

## Key Architecture Design

- **Hybrid Persistence**: Structured data is persisted as plain, git-friendly JSON collections in `.unified_brain/store/` (tracked by Git). A local SQLite database `memory.db` is maintained for rapid relational query support and transactional safety but is completely gitignored to avoid binary merge conflicts.
- **On-the-fly Reconstruction**: If the database file is deleted or absent (e.g. fresh git clone), the system dynamically rebuilds the SQLite database from the JSON store files upon startup.
- **Brain API Layer**: Caller logic interacts strictly with the `Brain` API class. Storage is treated as an implementation detail.
- **Event Log Timeline**: Every mutation logs an event record, establishing a full lineage of agent work.

---

## Directory Structure

```
~/UnifiedBrain/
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
│   ├── api.py                 # Brain API abstraction layer
│   ├── storage.py             # SQLite + JSON sync storage engine
│   ├── models.py              # Data models and schemas
│   └── compiler.py            # Status Markdown and JSON compiler
├── tests/                     # Unit test suite
│   └── test_brain.py
└── README.md                  # Project documentation
```

---

## CLI Usage Guide

### 1. Initialize Project Memory
```bash
python3 brain.py init --name "My Project" --desc "Project details" --goal "Build MVP"
```
*Effect*: Creates `.unified_brain/`, configures `.gitignore` to ignore `memory.db`, and creates the initial project entity.

### 2. Start Agent Session
```bash
python3 brain.py start --agent "Claude" --goal "Implement Auth Router"
```
*Effect*: Starts a session, creates an event log, and sets the active session context.

### 3. Add & Manage Tasks
```bash
# Add a task
python3 brain.py task add --title "Create database models" --desc "Define sqlite tables" --id TSK-001

# List all tasks
python3 brain.py task list

# Update task status / Assignee
python3 brain.py task update --id TSK-001 --status in_progress --agent "Claude"
python3 brain.py task update --id TSK-001 --status completed --agent "Claude"
```

### 4. Record Architectural Decisions (ADRs)
```bash
python3 brain.py decision --title "Use Python Stdlib Only" --context "Need zero dependencies" --decision "Use standard sqlite3 and json packages" --consequences "Saves dependency installations"
```

### 5. Check Project Status
Print a clean markdown status overview:
```bash
python3 brain.py status
```

### 6. End Agent Session
```bash
python3 brain.py end --status success --summary "Finished database models and completed tasks"
```
*Effect*: Marks session ended, compiles status, and outputs a suggested Git commit command.

### 7. Commit Changes to Git
```bash
python3 brain.py commit -m "feat(Claude): Finished database models"
```
*Effect*: Stages files, commits them, and links the resulting Git commit hash back to the completed session record.

---

## Running Automated Tests

Run the unit tests locally with:
```bash
python3 -m unittest discover -s tests
```
