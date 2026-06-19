from dataclasses import dataclass, asdict, field
from datetime import datetime, timezone
from typing import Optional, Dict, Any

def get_current_timestamp() -> str:
    # Use timezone-aware formatting compatible with standard JSON parsers
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

@dataclass
class Project:
    project_id: str
    name: str
    description: str
    goal: str
    current_phase: str = "MVP"
    status: str = "active"  # active, paused, completed
    created_at: str = field(default_factory=get_current_timestamp)
    updated_at: str = field(default_factory=get_current_timestamp)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Project':
        return cls(**data)

@dataclass
class Session:
    id: Optional[int]
    agent_name: str
    goal: str
    start_time: str = field(default_factory=get_current_timestamp)
    end_time: Optional[str] = None
    summary: Optional[str] = None
    status: str = "running"  # running, success, failed, incomplete
    commit_hash: Optional[str] = None
    project_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Session':
        return cls(**data)

@dataclass
class Task:
    id: str
    title: str
    description: str
    status: str = "todo"  # todo, in_progress, completed, blocked
    assigned_agent: Optional[str] = None
    created_at: str = field(default_factory=get_current_timestamp)
    updated_at: str = field(default_factory=get_current_timestamp)
    project_id: Optional[str] = None
    relevant_files: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Task':
        return cls(**data)

@dataclass
class Decision:
    id: str
    title: str
    context: str
    decision: str
    consequences: Optional[str] = None
    created_at: str = field(default_factory=get_current_timestamp)
    project_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Decision':
        return cls(**data)

@dataclass
class Event:
    event_id: str
    agent_name: str
    action: str  # create, update, complete, start, end, delete
    target_type: str  # project, session, task, decision
    target_id: str
    timestamp: str = field(default_factory=get_current_timestamp)
    project_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Event':
        return cls(**data)

@dataclass
class Agent:
    name: str
    description: str
    role: str
    status: str = "active"  # active, inactive

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Agent':
        return cls(**data)

@dataclass
class Handoff:
    handoff_id: str
    project_id: str
    session_id: int
    created_at: str
    what_was_done: str
    files_changed: str
    remains: str
    risks: str
    project_stage: str
    completion_percentage: int
    current_objective: str
    recommended_next_action: str
    critical_files: str
    next_task_id: Optional[str] = None
    next_agent: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Handoff':
        return cls(**data)
