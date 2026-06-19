import os
import json
import datetime
from typing import Dict, Any
from core.storage import Storage

def compile_status(storage: Storage):
    # Fetch active project ID first
    active_project_path = os.path.join(storage.workspace_path, "ACTIVE_PROJECT")
    active_project_id = None
    if os.path.exists(active_project_path):
        with open(active_project_path, "r", encoding="utf-8") as f:
            active_project_id = f.read().strip()
            
    if not active_project_id:
        return
        
    project = storage.get_project(active_project_id)
    if not project:
        return
        
    sessions = storage.list_sessions(active_project_id)
    tasks = storage.list_tasks(active_project_id)
    decisions = storage.list_decisions(active_project_id)
    events = storage.list_events(active_project_id)

    # Find current session
    current_session = None
    recent_sessions = []
    
    # Sort sessions by ID descending for recency
    sorted_sessions = sorted(sessions, key=lambda s: s.id if s.id else 0, reverse=True)
    for s in sorted_sessions:
        if s.status == "running":
            current_session = {
                "id": s.id,
                "agent_name": s.agent_name,
                "goal": s.goal,
                "start_time": s.start_time
            }
        else:
            recent_sessions.append({
                "id": s.id,
                "agent_name": s.agent_name,
                "goal": s.goal,
                "status": s.status,
                "summary": s.summary,
                "start_time": s.start_time,
                "end_time": s.end_time,
                "commit_hash": s.commit_hash
            })

    # Compile JSON status
    status_json: Dict[str, Any] = {
        "project_name": project.name,
        "project_id": project.project_id,
        "description": project.description,
        "goal": project.goal,
        "current_phase": project.current_phase,
        "status": project.status,
        "last_updated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "current_session": current_session,
        "recent_sessions": recent_sessions[:10], # Keep last 10
        "tasks": [t.to_dict() for t in tasks],
        "decisions": [d.to_dict() for d in decisions],
        "events": [e.to_dict() for e in events]
    }

    # Write status.json
    status_json_path = os.path.join(storage.ub_dir, "status.json")
    with open(status_json_path, "w", encoding="utf-8") as f:
        json.dump(status_json, f, indent=2, ensure_ascii=False)

    # Compile Markdown status
    md = []
    md.append(f"# Project Status: {project.name} ({project.project_id})")
    md.append("")
    md.append(f"**Phase**: `{project.current_phase}` | **Status**: `{project.status}` | **Last Updated**: `{status_json['last_updated']}`")
    md.append("")
    md.append("## Overview")
    md.append(f"**Description**: {project.description}")
    md.append("")
    md.append(f"**Main Goal**: {project.goal}")
    md.append("")

    if current_session:
        md.append("## 🏃 Active Session")
        md.append(f"- **Agent**: `{current_session['agent_name']}`")
        md.append(f"- **Goal**: {current_session['goal']}")
        md.append(f"- **Started At**: `{current_session['start_time']}`")
        md.append("")

    md.append("## 📋 Task Board")
    # Group tasks
    todo_tasks = [t for t in tasks if t.status == "todo"]
    ip_tasks = [t for t in tasks if t.status == "in_progress"]
    done_tasks = [t for t in tasks if t.status == "completed"]
    blocked_tasks = [t for t in tasks if t.status == "blocked"]

    md.append("### In Progress")
    if ip_tasks:
        for t in ip_tasks:
            assignee = f" (assigned to `{t.assigned_agent}`)" if t.assigned_agent else ""
            md.append(f"- `[{t.id}]` **{t.title}**{assignee}: {t.description}")
    else:
        md.append("_No tasks currently in progress_")
    md.append("")

    md.append("### Todo")
    if todo_tasks:
        for t in todo_tasks:
            md.append(f"- `[{t.id}]` **{t.title}**: {t.description}")
    else:
        md.append("_No tasks in todo list_")
    md.append("")

    md.append("### Completed")
    if done_tasks:
        for t in done_tasks:
            md.append(f"- `[{t.id}]` **{t.title}**")
    else:
        md.append("_No completed tasks_")
    md.append("")

    md.append("### Blocked")
    if blocked_tasks:
        for t in blocked_tasks:
            md.append(f"- `[{t.id}]` **{t.title}**: {t.description}")
    else:
        md.append("_No blocked tasks_")
    md.append("")

    md.append("## 🏛️ Architectural Decisions (ADRs)")
    if decisions:
        for d in decisions:
            md.append(f"### `{d.id}`: {d.title}")
            md.append(f"- **Context**: {d.context}")
            md.append(f"- **Decision**: {d.decision}")
            if d.consequences:
                md.append(f"- **Consequences**: {d.consequences}")
            md.append("")
    else:
        md.append("_No design decisions recorded yet_")
        md.append("")

    md.append("## 📜 Recent Sessions")
    if recent_sessions:
        for s in recent_sessions[:5]:
            commit_info = f" (Commit: `{s['commit_hash'][:7]}`)" if s['commit_hash'] else ""
            md.append(f"### Session #{s['id']} by `{s['agent_name']}` ({s['status']}){commit_info}")
            md.append(f"- **Goal**: {s['goal']}")
            md.append(f"- **Summary**: {s['summary']}")
            md.append(f"- **Ended At**: `{s['end_time']}`")
            md.append("")
    else:
        md.append("_No past sessions logged_")
        md.append("")

    md.append("## ⚡ Recent Event Logs")
    # Take last 10 events
    sorted_events = sorted(events, key=lambda e: e.timestamp, reverse=True)
    if sorted_events:
        for e in sorted_events[:10]:
            md.append(f"- `[{e.timestamp}]` `{e.agent_name}` ran `{e.action}` on `{e.target_type}` (`{e.target_id}`)")
    else:
        md.append("_No events recorded_")

    md.append("")

    # Write status.md
    status_md_path = os.path.join(storage.ub_dir, "status.md")
    with open(status_md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(md))
