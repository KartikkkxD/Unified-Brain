import uuid
import datetime
from typing import List, Optional
from core.models import Project, Session, Task, Decision, Event, Agent, Handoff
from core.storage import Storage
from core.compiler import compile_status

class Brain:
    def __init__(self, workspace_path: str):
        self.storage = Storage(workspace_path)

    def _get_current_agent(self) -> str:
        # Find the active running session to assign credit for events
        active = self.storage.get_active_session(self.get_active_project())
        return active.agent_name if active else "System"

    def _log_event(self, action: str, target_type: str, target_id: str, agent_name: Optional[str] = None, project_id: Optional[str] = None):
        event_id = f"EVT-{uuid.uuid4().hex[:8].upper()}"
        actor = agent_name if agent_name else self._get_current_agent()
        proj_id = project_id if project_id else self.get_active_project()
        event = Event(
            event_id=event_id,
            agent_name=actor,
            action=action,
            target_type=target_type,
            target_id=target_id,
            timestamp=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            project_id=proj_id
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
            created_at=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            updated_at=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        )
        self.storage.save_project(project)
        
        self._log_event("create", "project", project_id, agent_name="System", project_id=project_id)
        self.set_active_project(project_id)
        
        compile_status(self.storage)
        return project

    def get_project(self) -> Optional[Project]:
        return self.storage.get_project(self.get_active_project())

    def get_projects(self) -> List[Project]:
        return self.storage.list_projects()

    def start_session(self, agent_name: str, goal: str) -> Session:
        project_id = self.get_active_project()
        # Clean up any previously orphaned "running" sessions by marking them as "incomplete"
        active = self.storage.get_active_session(project_id)
        if active:
            active.status = "incomplete"
            active.summary = "Automatically terminated due to new session start."
            active.end_time = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            self.storage.save_session(active)
            self._log_event("end_incomplete", "session", str(active.id), agent_name="System", project_id=project_id)

        session = Session(
            id=None,
            agent_name=agent_name,
            goal=goal,
            status="running",
            start_time=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            project_id=project_id
        )
        saved_session = self.storage.save_session(session)
        self._log_event("start", "session", str(saved_session.id), agent_name=agent_name, project_id=project_id)
        compile_status(self.storage)
        return saved_session

    def end_session(self, status: str, summary: str, commit_hash: Optional[str] = None) -> Session:
        project_id = self.get_active_project()
        active = self.storage.get_active_session(project_id)
        if not active:
            raise ValueError("No active session is currently running.")
        
        if status not in ('success', 'failed', 'incomplete'):
            raise ValueError(f"Invalid status: {status}")
            
        active.status = status
        active.summary = summary
        active.end_time = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        active.commit_hash = commit_hash
        saved_session = self.storage.save_session(active)
        
        self._log_event("end", "session", str(saved_session.id), agent_name=saved_session.agent_name, project_id=project_id)
        
        # Auto-generate Handoff
        try:
            self.auto_generate_handoff(
                project_id=project_id,
                session_id=saved_session.id,
                what_was_done=summary
            )
        except Exception as e:
            print(f"Warning: Failed to auto-generate handoff: {e}")

        compile_status(self.storage)
        return saved_session

    def create_task(self, title: str, description: str, task_id: Optional[str] = None, relevant_files: Optional[str] = None) -> Task:
        if not task_id:
            task_id = f"TSK-{uuid.uuid4().hex[:6].upper()}"
        
        project_id = self.get_active_project()
        task = Task(
            id=task_id,
            title=title,
            description=description,
            status="todo",
            created_at=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            updated_at=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            project_id=project_id,
            relevant_files=relevant_files
        )
        self.storage.save_task(task)
        self._log_event("create", "task", task_id, project_id=project_id)
        compile_status(self.storage)
        return task

    def update_task(self, task_id: str, status: Optional[str] = None, assigned_agent: Optional[str] = None, relevant_files: Optional[str] = None, title: Optional[str] = None, description: Optional[str] = None) -> Task:
        task = self.storage.get_task(task_id)
        if not task:
            raise ValueError(f"Task with ID '{task_id}' not found.")
        
        if status:
            if status not in ('todo', 'in_progress', 'completed', 'blocked'):
                raise ValueError(f"Invalid status: {status}")
            task.status = status
        if assigned_agent is not None:
            task.assigned_agent = assigned_agent if assigned_agent.strip() else None
        if relevant_files is not None:
            task.relevant_files = relevant_files.strip() if relevant_files.strip() else None
        if title is not None:
            if not title.strip():
                raise ValueError("Task title cannot be empty.")
            task.title = title.strip()
        if description is not None:
            task.description = description.strip()
        
        task.updated_at = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.storage.save_task(task)
        self._log_event("update", "task", task_id, project_id=task.project_id)
        compile_status(self.storage)
        return task

    def add_decision(self, title: str, context: str, decision: str, consequences: Optional[str] = None, decision_id: Optional[str] = None) -> Decision:
        if not decision_id:
            decision_id = f"DEC-{uuid.uuid4().hex[:6].upper()}"
        
        project_id = self.get_active_project()
        adr = Decision(
            id=decision_id,
            title=title,
            context=context,
            decision=decision,
            consequences=consequences,
            created_at=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            project_id=project_id
        )
        self.storage.save_decision(adr)
        self._log_event("create", "decision", decision_id, project_id=project_id)
        compile_status(self.storage)
        return adr

    def get_events(self) -> List[Event]:
        return self.storage.list_events(self.get_active_project())
        
    def get_tasks(self) -> List[Task]:
        return self.storage.list_tasks(self.get_active_project())

    def get_decisions(self) -> List[Decision]:
        return self.storage.list_decisions(self.get_active_project())

    def get_sessions(self) -> List[Session]:
        return self.storage.list_sessions(self.get_active_project())

    def get_agents(self) -> List[Agent]:
        return self.storage.list_agents()

    def save_agent(self, name: str, description: str, role: str, status: str = "active") -> Agent:
        agent = Agent(name=name, description=description, role=role, status=status)
        self.storage.save_agent(agent)
        self._log_event("create", "agent", name)
        compile_status(self.storage)
        return agent

    # --- v0.2 Extensions ---
    def get_active_project(self) -> Optional[str]:
        import os
        active_project_path = os.path.join(self.storage.workspace_path, "ACTIVE_PROJECT")
        if not os.path.exists(active_project_path):
            return None
        with open(active_project_path, "r", encoding="utf-8") as f:
            project_id = f.read().strip()
        return project_id if project_id else None

    def set_active_project(self, project_id: str):
        import os
        active_project_path = os.path.join(self.storage.workspace_path, "ACTIVE_PROJECT")
        with open(active_project_path, "w", encoding="utf-8") as f:
            f.write(project_id.strip() + "\n")
        self._log_event("set_active", "project", project_id, project_id=project_id)
        compile_status(self.storage)

    def generate_boot_context(self) -> str:
        project = self.get_project()
        if not project:
            return (
                "PROJECT:\nNone\n\n"
                "GOAL:\nNone\n\n"
                "ACTIVE SESSION:\nNone\n\n"
                "NEXT PRIORITY TASK:\nNone\n\n"
                "RECENT DECISIONS:\nNone\n\n"
                "CURRENT STATUS:\nProject memory is not initialized in this workspace.\n\n"
                "RECOMMENDED NEXT ACTION:\nRun 'python brain.py init' to initialize project memory."
            )

        active_session = self.storage.get_active_session(project.project_id)
        active_session_str = active_session.agent_name if active_session else "None"

        tasks = self.get_tasks()
        blocked_tasks = [t for t in tasks if t.status == "blocked"]
        inprogress_tasks = [t for t in tasks if t.status == "in_progress"]
        todo_tasks = [t for t in tasks if t.status == "todo"]
        completed_tasks = [t for t in tasks if t.status == "completed"]

        # Prioritization algorithm
        next_task = None
        recommended_action = ""

        if blocked_tasks:
            blocked_tasks_sorted = sorted(blocked_tasks, key=lambda t: t.created_at)
            next_task = blocked_tasks_sorted[0]
            recommended_action = f"Resolve blocker on task {next_task.id}: {next_task.title}"
        elif inprogress_tasks:
            inprogress_tasks_sorted = sorted(inprogress_tasks, key=lambda t: t.created_at)
            next_task = inprogress_tasks_sorted[0]
            recommended_action = f"Continue working on task {next_task.id}: {next_task.title}"
        elif todo_tasks:
            todo_tasks_sorted = sorted(todo_tasks, key=lambda t: t.created_at)
            next_task = todo_tasks_sorted[0]
            recommended_action = f"Start working on task {next_task.id}: {next_task.title}"
        elif completed_tasks:
            recommended_action = "Project planning work: Define new tasks and milestones for the current phase."
        else:
            recommended_action = f"Define the first tasks for project '{project.name}' using 'python brain.py task add'."

        next_task_str = f"{next_task.id}: {next_task.title} ({next_task.status})" if next_task else "None"

        # Recent decisions
        recent_decs = sorted(self.get_decisions(), key=lambda d: d.created_at, reverse=True)[:3]
        if recent_decs:
            decisions_str = "\n".join([f"- {d.id}: {d.title}" for d in recent_decs])
        else:
            decisions_str = "None"

        # Current status summary
        stats = f"Tasks: {len(completed_tasks)} completed, {len(inprogress_tasks)} in progress, {len(todo_tasks)} todo, {len(blocked_tasks)} blocked."
        if active_session:
            current_status = f"Active session running by agent '{active_session.agent_name}'. Goal: {active_session.goal}. {stats}"
        else:
            current_status = f"No active session. Phase: {project.current_phase}. {stats}"

        briefing = [
            "PROJECT:",
            project.name,
            "",
            "GOAL:",
            project.goal,
            "",
            "ACTIVE SESSION:",
            active_session_str,
            "",
            "NEXT PRIORITY TASK:",
            next_task_str
        ]

        if next_task and next_task.status == "in_progress":
            briefing.extend([
                "",
                "TASK CONTEXT:",
                f"python3 brain.py task-context {next_task.id}"
            ])

        briefing.extend([
            "",
            "RECENT DECISIONS:",
            decisions_str,
            "",
            "CURRENT STATUS:",
            current_status,
            "",
            "RECOMMENDED NEXT ACTION:",
            recommended_action
        ])
        return "\n".join(briefing)

    def generate_task_context(self, task_id: str) -> str:
        task = self.storage.get_task(task_id)
        if not task:
            raise ValueError(f"Task with ID '{task_id}' not found.")
            
        project = self.get_project()
        project_str = f"{project.name} (Goal: {project.goal})" if project else "None"
        
        decisions = self.get_decisions()
        if decisions:
            decisions_str = "\n".join([f"- {d.id}: {d.title}" for d in decisions])
        else:
            decisions_str = "None"
            
        files_str = "None"
        if task.relevant_files:
            files_list = [f.strip() for f in task.relevant_files.split(",") if f.strip()]
            if files_list:
                files_str = "\n".join([f"- {f}" for f in files_list])
                
        if task.status == "todo":
            rec_action = f"Start working on task {task.id}: {task.title}"
        elif task.status == "in_progress":
            rec_action = f"Continue working on task {task.id}: {task.title}"
        elif task.status == "blocked":
            rec_action = f"Resolve blocker on task {task.id}: {task.title}"
        else:
            rec_action = f"Task {task.id} is completed."
            
        assigned_str = task.assigned_agent if task.assigned_agent else "Unassigned"
        
        context_parts = [
            "TASK:",
            task.id,
            "",
            "TITLE:",
            task.title,
            "",
            "DESCRIPTION:",
            task.description,
            "",
            "STATUS:",
            task.status,
            "",
            "ASSIGNED AGENT:",
            assigned_str,
            "",
            "PROJECT:",
            project_str,
            "",
            "RELATED DECISIONS:",
            decisions_str,
            "",
            "RELEVANT FILES:",
            files_str,
            "",
            "RECOMMENDED ACTION:",
            rec_action
        ]
        return "\n".join(context_parts)

    def auto_generate_handoff(self, project_id: str, session_id: int, what_was_done: str) -> Handoff:
        tasks = self.storage.list_tasks(project_id)
        total_tasks = len(tasks)
        completed_tasks = len([t for t in tasks if t.status == "completed"])
        completion_pct = int((completed_tasks / total_tasks) * 100) if total_tasks > 0 else 0

        project = self.storage.get_project(project_id)
        project_stage = project.current_phase if project else "MVP"
        current_objective = project.goal if project else "Verification"

        blocked_tasks = [t for t in tasks if t.status == "blocked"]
        inprogress_tasks = [t for t in tasks if t.status == "in_progress"]
        todo_tasks = [t for t in tasks if t.status == "todo"]

        next_task = None
        recommended_action = "Project planning work: Define new tasks and milestones."
        if blocked_tasks:
            next_task = sorted(blocked_tasks, key=lambda t: t.created_at)[0]
            recommended_action = f"Resolve blocker on task {next_task.id}: {next_task.title}"
        elif inprogress_tasks:
            next_task = sorted(inprogress_tasks, key=lambda t: t.created_at)[0]
            recommended_action = f"Continue working on task {next_task.id}: {next_task.title}"
        elif todo_tasks:
            next_task = sorted(todo_tasks, key=lambda t: t.created_at)[0]
            recommended_action = f"Start working on task {next_task.id}: {next_task.title}"

        files_changed_list = []
        try:
            import subprocess
            res = subprocess.run(["git", "diff", "--name-only"], capture_output=True, text=True, check=True)
            files_changed_list = [f.strip() for f in res.stdout.split("\n") if f.strip()]
        except Exception:
            pass

        if not files_changed_list and next_task and next_task.relevant_files:
            files_changed_list = [f.strip() for f in next_task.relevant_files.split(",") if f.strip()]

        files_changed = ",".join(files_changed_list) if files_changed_list else "None"
        critical_files = ",".join(files_changed_list[:3]) if files_changed_list else "None"

        remains_list = [f"{t.id}: {t.title}" for t in tasks if t.status != "completed"]
        remains = "; ".join(remains_list) if remains_list else "No remaining tasks."

        risks_list = [f"Blocked: {t.title}" for t in tasks if t.status == "blocked"]
        risks = "; ".join(risks_list) if risks_list else "No known blockers or high risks."

        next_task_id = next_task.id if next_task else None
        next_agent = next_task.assigned_agent if next_task else None

        return self.add_handoff(
            project_id=project_id,
            session_id=session_id,
            what_was_done=what_was_done,
            files_changed=files_changed,
            remains=remains,
            risks=risks,
            project_stage=project_stage,
            completion_percentage=completion_pct,
            current_objective=current_objective,
            recommended_next_action=recommended_action,
            critical_files=critical_files,
            next_task_id=next_task_id,
            next_agent=next_agent
        )

    def add_handoff(
        self, project_id: str, session_id: int, what_was_done: str, files_changed: str,
        remains: str, risks: str, project_stage: str, completion_percentage: int,
        current_objective: str, recommended_next_action: str, critical_files: str,
        next_task_id: Optional[str] = None, next_agent: Optional[str] = None, handoff_id: Optional[str] = None
    ) -> Handoff:
        if not handoff_id:
            handoff_id = f"HDF-{uuid.uuid4().hex[:6].upper()}"

        handoff = Handoff(
            handoff_id=handoff_id,
            project_id=project_id,
            session_id=session_id,
            created_at=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            what_was_done=what_was_done,
            files_changed=files_changed,
            remains=remains,
            risks=risks,
            project_stage=project_stage,
            completion_percentage=completion_percentage,
            current_objective=current_objective,
            recommended_next_action=recommended_next_action,
            critical_files=critical_files,
            next_task_id=next_task_id,
            next_agent=next_agent
        )
        self.storage.save_handoff(handoff)
        self._log_event("create", "handoff", handoff_id, project_id=project_id)
        compile_status(self.storage)
        return handoff

    def get_latest_handoff(self, project_id: str) -> Optional[Handoff]:
        return self.storage.get_latest_handoff(project_id)

    def get_handoffs(self, project_id: Optional[str] = None) -> List[Handoff]:
        p_id = project_id if project_id else self.get_active_project()
        return self.storage.list_handoffs(p_id)
