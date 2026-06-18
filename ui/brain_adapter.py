#!/usr/bin/env python3
import json
import os
import sys
import traceback
from typing import Any, Dict, List, Optional

DEFAULT_WORKSPACE_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if DEFAULT_WORKSPACE_ROOT not in sys.path:
    sys.path.insert(0, DEFAULT_WORKSPACE_ROOT)

from core.api import Brain  # noqa: E402


def to_dict(value: Any) -> Optional[Dict[str, Any]]:
    if value is None:
        return None
    return value.to_dict()


def to_list(values: List[Any]) -> List[Dict[str, Any]]:
    return [value.to_dict() for value in values]


def extract_section(text: str, heading: str) -> str:
    marker = f"{heading}:\n"
    if marker not in text:
        return ""

    remainder = text.split(marker, 1)[1]
    next_heading_index = remainder.find("\n\n")
    if next_heading_index == -1:
        return remainder.strip()
    return remainder[:next_heading_index].strip()


def get_brain() -> Brain:
    workspace_root = os.environ.get("UNIFIED_BRAIN_WORKSPACE", DEFAULT_WORKSPACE_ROOT)
    return Brain(workspace_root)


def build_snapshot(brain: Brain) -> Dict[str, Any]:
    project = brain.get_project()
    projects = brain.get_projects()
    sessions = brain.get_sessions()
    tasks = brain.get_tasks()
    decisions = brain.get_decisions()
    events = brain.get_events()
    boot_context = brain.generate_boot_context()

    active_session = None
    for session in sessions:
        if session.status == "running":
            active_session = session
            break

    return {
        "activeProjectId": brain.get_active_project(),
        "projects": to_list(projects),
        "project": to_dict(project),
        "sessions": to_list(sorted(sessions, key=lambda item: item.id or 0, reverse=True)[:10]),
        "activeSession": to_dict(active_session),
        "tasks": to_list(tasks),
        "decisions": to_list(sorted(decisions, key=lambda item: item.created_at, reverse=True)),
        "events": to_list(sorted(events, key=lambda item: item.timestamp, reverse=True)[:20]),
        "bootContext": boot_context,
        "nextPriorityTask": extract_section(boot_context, "NEXT PRIORITY TASK"),
        "recommendedAction": extract_section(boot_context, "RECOMMENDED NEXT ACTION")
    }


def require_string(params: Dict[str, Any], key: str) -> str:
    value = params.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Missing required field: {key}")
    return value.strip()


def handle_request(request: Dict[str, Any]) -> Dict[str, Any]:
    brain = get_brain()
    action = request.get("action")
    params = request.get("params") or {}
    if not isinstance(params, dict):
        raise ValueError("params must be an object")

    if action == "snapshot":
        return build_snapshot(brain)

    if action == "set_active_project":
        project_id = require_string(params, "projectId")
        brain.set_active_project(project_id)
        return build_snapshot(brain)

    if action == "create_task":
        title = require_string(params, "title")
        description = require_string(params, "description")
        relevant_files = params.get("relevantFiles")
        if relevant_files is not None and not isinstance(relevant_files, str):
            raise ValueError("relevantFiles must be a string")
        brain.create_task(title=title, description=description, relevant_files=relevant_files)
        return build_snapshot(brain)

    if action == "update_task":
        task_id = require_string(params, "id")
        status = require_string(params, "status")
        brain.update_task(task_id=task_id, status=status)
        return build_snapshot(brain)

    if action == "boot_context":
        return {"output": brain.generate_boot_context()}

    if action == "task_context":
        task_id = require_string(params, "taskId")
        return {"output": brain.generate_task_context(task_id)}

    raise ValueError(f"Unknown action: {action}")


def main() -> int:
    try:
        raw_request = sys.stdin.read()
        request = json.loads(raw_request or "{}")
        result = handle_request(request)
        print(json.dumps({"ok": True, "data": result}))
        return 0
    except Exception as exc:
        print(traceback.format_exc(), file=sys.stderr)
        print(json.dumps({"ok": False, "error": str(exc)}))
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
