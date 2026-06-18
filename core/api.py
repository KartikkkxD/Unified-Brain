import uuid
import datetime
from typing import List, Optional
from core.models import Project, Session, Task, Decision, Event
from core.storage import Storage
from core.compiler import compile_status

class Brain:
    def __init__(self, workspace_path: str):
        self.storage = Storage(workspace_path)

    def _get_current_agent(self) -> str:
        # Find the active running session to assign credit for events
        active = self.storage.get_active_session()
        return active.agent_name if active else "System"

    def _log_event(self, action: str, target_type: str, target_id: str, agent_name: Optional[str] = None):
        event_id = f"EVT-{uuid.uuid4().hex[:8].upper()}"
        actor = agent_name if agent_name else self._get_current_agent()
        event = Event(
            event_id=event_id,
            agent_name=actor,
            action=action,
            target_type=target_type,
            target_id=target_id,
            timestamp=datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
        )
        self.storage.save_event(event)

    def init_project(self, name: str, description: str, goal: str, project_id: Optional[str] = None) -> Project:
        if not project_id:
            project_id = f"PRJ-{uuid.uuid4().hex[:8].upper()}"
        
        project = Project(
            project_id=project_id,
            name=name,
            description=description,
            goal=goal,
            created_at=datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
            updated_at=datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
        )
        self.storage.save_project(project)
        self._log_event("create", "project", project_id, agent_name="System")
        compile_status(self.storage)
        return project

    def get_project(self) -> Optional[Project]:
        return self.storage.get_project()

    def start_session(self, agent_name: str, goal: str) -> Session:
        # Clean up any previously orphaned "running" sessions by marking them as "incomplete"
        active = self.storage.get_active_session()
        if active:
            active.status = "incomplete"
            active.summary = "Automatically terminated due to new session start."
            active.end_time = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
            self.storage.save_session(active)
            self._log_event("end_incomplete", "session", str(active.id), agent_name="System")

        session = Session(
            id=None,
            agent_name=agent_name,
            goal=goal,
            status="running",
            start_time=datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
        )
        saved_session = self.storage.save_session(session)
        self._log_event("start", "session", str(saved_session.id), agent_name=agent_name)
        compile_status(self.storage)
        return saved_session

    def end_session(self, status: str, summary: str, commit_hash: Optional[str] = None) -> Session:
        active = self.storage.get_active_session()
        if not active:
            raise ValueError("No active session is currently running.")
        
        if status not in ('success', 'failed', 'incomplete'):
            raise ValueError(f"Invalid status: {status}")
            
        active.status = status
        active.summary = summary
        active.end_time = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
        active.commit_hash = commit_hash
        saved_session = self.storage.save_session(active)
        
        self._log_event("end", "session", str(saved_session.id), agent_name=saved_session.agent_name)
        compile_status(self.storage)
        return saved_session

    def create_task(self, title: str, description: str, task_id: Optional[str] = None) -> Task:
        if not task_id:
            task_id = f"TSK-{uuid.uuid4().hex[:6].upper()}"
        
        task = Task(
            id=task_id,
            title=title,
            description=description,
            status="todo",
            created_at=datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
            updated_at=datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
        )
        self.storage.save_task(task)
        self._log_event("create", "task", task_id)
        compile_status(self.storage)
        return task

    def update_task(self, task_id: str, status: Optional[str] = None, assigned_agent: Optional[str] = None) -> Task:
        task = self.storage.get_task(task_id)
        if not task:
            raise ValueError(f"Task with ID '{task_id}' not found.")
        
        if status:
            if status not in ('todo', 'in_progress', 'completed', 'blocked'):
                raise ValueError(f"Invalid status: {status}")
            task.status = status
        if assigned_agent is not None:
            task.assigned_agent = assigned_agent
        
        task.updated_at = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
        self.storage.save_task(task)
        self._log_event("update", "task", task_id)
        compile_status(self.storage)
        return task

    def add_decision(self, title: str, context: str, decision: str, consequences: Optional[str] = None, decision_id: Optional[str] = None) -> Decision:
        if not decision_id:
            decision_id = f"DEC-{uuid.uuid4().hex[:6].upper()}"
        
        adr = Decision(
            id=decision_id,
            title=title,
            context=context,
            decision=decision,
            consequences=consequences,
            created_at=datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
        )
        self.storage.save_decision(adr)
        self._log_event("create", "decision", decision_id)
        compile_status(self.storage)
        return adr

    def get_events(self) -> List[Event]:
        return self.storage.list_events()
        
    def get_tasks(self) -> List[Task]:
        return self.storage.list_tasks()

    def get_decisions(self) -> List[Decision]:
        return self.storage.list_decisions()

    def get_sessions(self) -> List[Session]:
        return self.storage.list_sessions()
