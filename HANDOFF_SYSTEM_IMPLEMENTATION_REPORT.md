# TSK-013 — Handoff System Implementation Report

This report documents the design, implementation, and verification of the **Handoff System** (TSK-013) within the Unified Brain system.

---

## 1. Architectural Decisions

We modeled **Handoffs** as a first-class entity rather than embedding them inside sessions or projects. This guarantees:
1. **Clear Responsibilities**: Projects, Tasks, Sessions, Decisions, Agents, and Handoffs remain separate with independent storage layers.
2. **Project State Representation**: A Handoff acts as a full project snapshot (stage, completion percentage, current objective, recommended action, critical files, remains, and risks) to answer *What happened?*, *Where are we?*, and *What happens next?* for any newly booted agent.
3. **Hybrid Persistence**: Stored as git-friendly prettified JSON (`.unified_brain/store/handoffs.json`) for auditability, and synced to a local SQLite cache database (`.unified_brain/memory.db`) for relational querying power.

---

## 2. Database Schema

The SQLite schema utilizes foreign keys to ensure integrity:

```sql
CREATE TABLE IF NOT EXISTS handoffs (
    handoff_id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    session_id INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    what_was_done TEXT NOT NULL,
    files_changed TEXT NOT NULL,
    remains TEXT NOT NULL,
    risks TEXT NOT NULL,
    project_stage TEXT NOT NULL,
    completion_percentage INTEGER NOT NULL,
    current_objective TEXT NOT NULL,
    recommended_next_action TEXT NOT NULL,
    critical_files TEXT NOT NULL,
    next_task_id TEXT,
    next_agent TEXT,
    FOREIGN KEY(project_id) REFERENCES project(project_id),
    FOREIGN KEY(session_id) REFERENCES sessions(id)
);
```

---

## 3. Automatic Generation Logic

When a session ends using `python3 brain.py end` or through the Web UI modal, the system automatically calls `auto_generate_handoff` to compile the handoff:

1. **Completion Percentage**: Calculated dynamically using total tasks versus completed tasks.
2. **Current Objective & Stage**: Inferred from the active project's goals and current phase.
3. **Recommended Action & Next Task**: Calculated by checking for blocked tasks, then in-progress tasks, then todo tasks, prioritizing the oldest created task in the highest priority bucket.
4. **Critical Files & Files Changed**: The system executes `git diff --name-only` to find files modified during the session. If no git changes are detected, it falls back to the active task's listed relevant files. The first 3 modified files are designated as `critical_files` that future agents should inspect first.
5. **Next Agent**: Extracted from the assignee of the priority next task.

---

## 4. Latest Handoff Retrieval API

The Brain API exposes:
```python
def get_latest_handoff(self, project_id: str) -> Optional[Handoff]:
    return self.storage.get_latest_handoff(project_id)
```
This is mapped to the React web app via the local UI adapter bridge, returning the `latestHandoff` state as part of the initial and mutated snapshots.

---

## 5. CLI Usage & Demonstration

### Handoff List
```bash
$ python3 brain.py handoff list
Handoff ID   | Session | Stage      | Progress | Created At          
------------------------------------------------------------------------------
HDF-DA5FAF   | 7       | MVP        |      66% | 2026-06-19T21:55:21Z
```

### Handoff Show
```bash
$ python3 brain.py handoff show HDF-DA5FAF
Handoff: HDF-DA5FAF
Session: #7 | Created At: 2026-06-19T21:55:21Z
Project Stage: MVP | Completion: 66%
Current Objective: Verify multi-agent persistence
Recommended Next Action: Start working on task TSK-BBFEF9: Finish TSK-013 Verification
Critical Files: .unified_brain/status.json,.unified_brain/status.md,.unified_brain/store/events.json
--------------------------------------------------
What Was Done:
Completed the implementation of TSK-013 first-class Handoff system including storage layers, CLI commands, and React components.

Files Changed:
.unified_brain/status.json,.unified_brain/status.md,.unified_brain/store/events.json,.unified_brain/store/sessions.json,.unified_brain/store/tasks.json,ACTIVE_PROJECT,brain.py,core/api.py,core/compiler.py,core/models.py,core/storage.py,src/App.tsx,src/api/brainClient.ts,src/components/ContextPanels.tsx,src/components/DecisionList.tsx,src/components/Sidebar.tsx,src/components/TaskBoard.tsx,src/types.ts,tests/test_brain.py,tests/test_ui_adapter.py,ui/brain_adapter.py,vite.config.ts

Remaining Work:
TSK-BBFEF9: Finish TSK-013 Verification

Risks / Notes:
No known blockers or high risks.

Next Task: TSK-BBFEF9
Next Agent: Codex
```

---

## 6. Frontend Layout & Modals

- **Snapshot Card**: Positioned prominently in the Handoffs section, rendering the active stage, completion percentage progress bar (emerald themed), recommended next actions (with play button), and critical files to inspect.
- **Details accordion**: Summarizes completed work, files touched (as mono tags), remaining tasks, and blocker risks.
- **Past History Accordion**: Collapses previous handoff records cleanly.
- **Manual Record Handoff Modal**: Available on the dashboard to override or compile a state snapshot manually at any time.
