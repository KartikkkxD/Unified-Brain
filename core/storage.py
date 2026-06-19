import os
import json
import sqlite3
from typing import List, Dict, Any, Optional
from core.models import Project, Session, Task, Decision, Event, Agent, Handoff

class Storage:
    def __init__(self, workspace_path: str):
        self.workspace_path = workspace_path
        self.ub_dir = os.path.join(workspace_path, ".unified_brain")
        self.store_dir = os.path.join(self.ub_dir, "store")
        self.db_path = os.path.join(self.ub_dir, "memory.db")
        
        # Ensure directories exist
        os.makedirs(self.store_dir, exist_ok=True)
        
        # Rebuild/init DB if needed
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        # Enable Foreign Keys
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _init_db(self):
        # Delete legacy DB if it doesn't have project_id in sessions table
        if os.path.exists(self.db_path):
            try:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                cursor.execute("PRAGMA table_info(sessions);")
                columns = [row[1] for row in cursor.fetchall()]
                conn.close()
                if columns and "project_id" not in columns:
                    os.remove(self.db_path)
            except Exception:
                pass

        # Create SQLite database schema
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS project (
            project_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            description TEXT,
            goal TEXT NOT NULL,
            current_phase TEXT DEFAULT 'MVP',
            status TEXT CHECK(status IN ('active', 'paused', 'completed')) DEFAULT 'active',
            created_at TEXT,
            updated_at TEXT
        );
        """)
        
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            agent_name TEXT NOT NULL,
            start_time TEXT,
            end_time TEXT,
            goal TEXT NOT NULL,
            summary TEXT,
            status TEXT CHECK(status IN ('running', 'success', 'failed', 'incomplete')) DEFAULT 'running',
            commit_hash TEXT,
            project_id TEXT
        );
        """)
        
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            description TEXT,
            status TEXT CHECK(status IN ('todo', 'in_progress', 'completed', 'blocked')) DEFAULT 'todo',
            assigned_agent TEXT,
            created_at TEXT,
            updated_at TEXT,
            project_id TEXT,
            relevant_files TEXT
        );
        """)
        
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS decisions (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            context TEXT NOT NULL,
            decision TEXT NOT NULL,
            consequences TEXT,
            created_at TEXT,
            project_id TEXT
        );
        """)
        
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS events (
            event_id TEXT PRIMARY KEY,
            timestamp TEXT,
            agent_name TEXT NOT NULL,
            action TEXT NOT NULL,
            target_type TEXT NOT NULL,
            target_id TEXT NOT NULL,
            project_id TEXT
        );
        """)
        
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS agents (
            name TEXT PRIMARY KEY,
            description TEXT,
            role TEXT NOT NULL,
            status TEXT CHECK(status IN ('active', 'inactive')) DEFAULT 'active'
        );
        """)
        
        cursor.execute("""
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
        """)
        
        conn.commit()
        conn.close()

        # Rebuild SQLite cache from JSON if SQLite cache is empty
        # or if SQLite was just created/empty but JSON store has records.
        self._sync_db_from_json()

    def _sync_db_from_json(self):
        """Rebuilds the local SQLite db cache from the git-tracked JSON files."""
        # Migrate project.json to projects.json if needed
        projects_data = self._read_json("projects.json")
        if projects_data is None:
            legacy_project = self._read_json("project.json")
            if legacy_project:
                if isinstance(legacy_project, dict):
                    projects_data = [legacy_project]
                elif isinstance(legacy_project, list):
                    projects_data = legacy_project
                self._write_json("projects.json", projects_data)
                try:
                    os.remove(os.path.join(self.store_dir, "project.json"))
                except Exception:
                    pass
            else:
                projects_data = []

        sessions_data = self._read_json("sessions.json", default=[])
        tasks_data = self._read_json("tasks.json", default=[])
        decisions_data = self._read_json("decisions.json", default=[])
        events_data = self._read_json("events.json", default=[])
        agents_data = self._read_json("agents.json")
        handoffs_data = self._read_json("handoffs.json", default=[])
        if not agents_data:
            agents_data = [
                {"name": "GPT", "description": "GPT planner agent", "role": "Planner", "status": "active"},
                {"name": "Codex", "description": "Codex builder agent", "role": "Builder", "status": "active"},
                {"name": "Antigravity", "description": "Antigravity engineering agent", "role": "Engineer", "status": "active"}
            ]
            self._write_json("agents.json", agents_data)

        conn = self._get_connection()
        cursor = conn.cursor()

        # Clear existing records in reverse dependency order (child tables first) to prevent foreign key integrity errors
        cursor.execute("DELETE FROM handoffs;")
        cursor.execute("DELETE FROM events;")
        cursor.execute("DELETE FROM decisions;")
        cursor.execute("DELETE FROM tasks;")
        cursor.execute("DELETE FROM sessions;")
        cursor.execute("DELETE FROM project;")
        cursor.execute("DELETE FROM agents;")

        for proj in projects_data:
            cursor.execute("""
            INSERT INTO project (project_id, name, description, goal, current_phase, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                proj.get("project_id"),
                proj.get("name"),
                proj.get("description"),
                proj.get("goal"),
                proj.get("current_phase", "MVP"),
                proj.get("status", "active"),
                proj.get("created_at"),
                proj.get("updated_at")
            ))

        for session in sessions_data:
            cursor.execute("""
            INSERT INTO sessions (id, agent_name, start_time, end_time, goal, summary, status, commit_hash, project_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                session.get("id"),
                session.get("agent_name"),
                session.get("start_time"),
                session.get("end_time"),
                session.get("goal"),
                session.get("summary"),
                session.get("status"),
                session.get("commit_hash"),
                session.get("project_id")
            ))

        for task in tasks_data:
            cursor.execute("""
            INSERT INTO tasks (id, title, description, status, assigned_agent, created_at, updated_at, project_id, relevant_files)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                task.get("id"),
                task.get("title"),
                task.get("description"),
                task.get("status"),
                task.get("assigned_agent"),
                task.get("created_at"),
                task.get("updated_at"),
                task.get("project_id"),
                task.get("relevant_files")
            ))

        for dec in decisions_data:
            cursor.execute("""
            INSERT INTO decisions (id, title, context, decision, consequences, created_at, project_id)
            VALUES (?, ?, ?, ?, ?, ?, ?);
            """, (
                dec.get("id"),
                dec.get("title"),
                dec.get("context"),
                dec.get("decision"),
                dec.get("consequences"),
                dec.get("created_at"),
                dec.get("project_id")
            ))

        for evt in events_data:
            cursor.execute("""
            INSERT INTO events (event_id, timestamp, agent_name, action, target_type, target_id, project_id)
            VALUES (?, ?, ?, ?, ?, ?, ?);
            """, (
                evt.get("event_id"),
                evt.get("timestamp"),
                evt.get("agent_name"),
                evt.get("action"),
                evt.get("target_type"),
                evt.get("target_id"),
                evt.get("project_id")
            ))

        for agent in agents_data:
            cursor.execute("""
            INSERT INTO agents (name, description, role, status)
            VALUES (?, ?, ?, ?);
            """, (
                agent.get("name"),
                agent.get("description"),
                agent.get("role"),
                agent.get("status", "active")
            ))

        for h in handoffs_data:
            cursor.execute("""
            INSERT INTO handoffs (
                handoff_id, project_id, session_id, created_at, what_was_done, files_changed, remains, risks,
                project_stage, completion_percentage, current_objective, recommended_next_action, critical_files,
                next_task_id, next_agent
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                h.get("handoff_id"),
                h.get("project_id"),
                h.get("session_id"),
                h.get("created_at"),
                h.get("what_was_done"),
                h.get("files_changed"),
                h.get("remains"),
                h.get("risks"),
                h.get("project_stage"),
                h.get("completion_percentage"),
                h.get("current_objective"),
                h.get("recommended_next_action"),
                h.get("critical_files"),
                h.get("next_task_id"),
                h.get("next_agent")
            ))

        conn.commit()
        conn.close()

    def _read_json(self, filename: str, default: Any = None) -> Any:
        path = os.path.join(self.store_dir, filename)
        if not os.path.exists(path):
            return default
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except json.JSONDecodeError:
            return default

    def _write_json(self, filename: str, data: Any):
        path = os.path.join(self.store_dir, filename)
        # Write prettified JSON to make it human-readable and Git-friendly
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    # --- Project Persistence ---
    def save_project(self, project: Project):
        # 1. Write JSON
        projects = self._read_json("projects.json")
        if projects is None:
            projects = []
        
        updated_projects = []
        found = False
        for p in projects:
            if p.get("project_id") == project.project_id:
                updated_projects.append(project.to_dict())
                found = True
            else:
                updated_projects.append(p)
        if not found:
            updated_projects.append(project.to_dict())
        self._write_json("projects.json", updated_projects)
        
        # Cleanup legacy project.json if exists
        legacy_project_path = os.path.join(self.store_dir, "project.json")
        if os.path.exists(legacy_project_path):
            try:
                os.remove(legacy_project_path)
            except Exception:
                pass
        
        # 2. Write SQLite
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
        INSERT OR REPLACE INTO project (project_id, name, description, goal, current_phase, status, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?);
        """, (
            project.project_id,
            project.name,
            project.description,
            project.goal,
            project.current_phase,
            project.status,
            project.created_at,
            project.updated_at
        ))
        conn.commit()
        conn.close()

    def get_project(self, project_id: Optional[str] = None) -> Optional[Project]:
        conn = self._get_connection()
        cursor = conn.cursor()
        if project_id:
            cursor.execute("SELECT * FROM project WHERE project_id = ?;", (project_id,))
        else:
            cursor.execute("SELECT * FROM project LIMIT 1;")
        row = cursor.fetchone()
        conn.close()
        if row:
            return Project(
                project_id=row["project_id"],
                name=row["name"],
                description=row["description"],
                goal=row["goal"],
                current_phase=row["current_phase"],
                status=row["status"],
                created_at=row["created_at"],
                updated_at=row["updated_at"]
            )
        return None

    def list_projects(self) -> List[Project]:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM project ORDER BY created_at ASC;")
        rows = cursor.fetchall()
        conn.close()
        return [
            Project(
                project_id=row["project_id"],
                name=row["name"],
                description=row["description"],
                goal=row["goal"],
                current_phase=row["current_phase"],
                status=row["status"],
                created_at=row["created_at"],
                updated_at=row["updated_at"]
            )
            for row in rows
        ]

    # --- Session Persistence ---
    def save_session(self, session: Session) -> Session:
        # Load all sessions
        sessions = self._read_json("sessions.json", default=[])
        
        conn = self._get_connection()
        cursor = conn.cursor()
        
        if session.id is None:
            # New Session - Find next ID
            next_id = max([s.get("id", 0) for s in sessions], default=0) + 1
            session.id = next_id
            
            # Add to JSON
            sessions.append(session.to_dict())
            self._write_json("sessions.json", sessions)
            
            # Add to SQLite
            cursor.execute("""
            INSERT INTO sessions (id, agent_name, start_time, end_time, goal, summary, status, commit_hash, project_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                session.id,
                session.agent_name,
                session.start_time,
                session.end_time,
                session.goal,
                session.summary,
                session.status,
                session.commit_hash,
                session.project_id
            ))
        else:
            # Update existing
            updated_sessions = []
            found = False
            for s in sessions:
                if s.get("id") == session.id:
                    updated_sessions.append(session.to_dict())
                    found = True
                else:
                    updated_sessions.append(s)
            if not found:
                updated_sessions.append(session.to_dict())
            self._write_json("sessions.json", updated_sessions)
            
            cursor.execute("""
            INSERT OR REPLACE INTO sessions (id, agent_name, start_time, end_time, goal, summary, status, commit_hash, project_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                session.id,
                session.agent_name,
                session.start_time,
                session.end_time,
                session.goal,
                session.summary,
                session.status,
                session.commit_hash,
                session.project_id
            ))
            
        conn.commit()
        conn.close()
        return session

    def get_session(self, session_id: int) -> Optional[Session]:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM sessions WHERE id = ?;", (session_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return Session(
                id=row["id"],
                agent_name=row["agent_name"],
                start_time=row["start_time"],
                end_time=row["end_time"],
                goal=row["goal"],
                summary=row["summary"],
                status=row["status"],
                commit_hash=row["commit_hash"],
                project_id=row["project_id"]
            )
        return None

    def get_active_session(self, project_id: Optional[str] = None) -> Optional[Session]:
        conn = self._get_connection()
        cursor = conn.cursor()
        if project_id:
            cursor.execute("SELECT * FROM sessions WHERE status = 'running' AND project_id = ? ORDER BY id DESC LIMIT 1;", (project_id,))
        else:
            cursor.execute("SELECT * FROM sessions WHERE status = 'running' ORDER BY id DESC LIMIT 1;")
        row = cursor.fetchone()
        conn.close()
        if row:
            return Session(
                id=row["id"],
                agent_name=row["agent_name"],
                start_time=row["start_time"],
                end_time=row["end_time"],
                goal=row["goal"],
                summary=row["summary"],
                status=row["status"],
                commit_hash=row["commit_hash"],
                project_id=row["project_id"]
            )
        return None

    def list_sessions(self, project_id: Optional[str] = None) -> List[Session]:
        conn = self._get_connection()
        cursor = conn.cursor()
        if project_id:
            cursor.execute("SELECT * FROM sessions WHERE project_id = ? ORDER BY id ASC;", (project_id,))
        else:
            cursor.execute("SELECT * FROM sessions ORDER BY id ASC;")
        rows = cursor.fetchall()
        conn.close()
        return [
            Session(
                id=row["id"],
                agent_name=row["agent_name"],
                start_time=row["start_time"],
                end_time=row["end_time"],
                goal=row["goal"],
                summary=row["summary"],
                status=row["status"],
                commit_hash=row["commit_hash"],
                project_id=row["project_id"]
            )
            for row in rows
        ]

    # --- Task Persistence ---
    def save_task(self, task: Task):
        # 1. Update JSON
        tasks = self._read_json("tasks.json", default=[])
        updated_tasks = []
        found = False
        for t in tasks:
            if t.get("id") == task.id:
                updated_tasks.append(task.to_dict())
                found = True
            else:
                updated_tasks.append(t)
        if not found:
            updated_tasks.append(task.to_dict())
        self._write_json("tasks.json", updated_tasks)

        # 2. Update SQLite
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
        INSERT OR REPLACE INTO tasks (id, title, description, status, assigned_agent, created_at, updated_at, project_id, relevant_files)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
        """, (
            task.id,
            task.title,
            task.description,
            task.status,
            task.assigned_agent,
            task.created_at,
            task.updated_at,
            task.project_id,
            task.relevant_files
        ))
        conn.commit()
        conn.close()

    def get_task(self, task_id: str) -> Optional[Task]:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM tasks WHERE id = ?;", (task_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return Task(
                id=row["id"],
                title=row["title"],
                description=row["description"],
                status=row["status"],
                assigned_agent=row["assigned_agent"],
                created_at=row["created_at"],
                updated_at=row["updated_at"],
                project_id=row["project_id"],
                relevant_files=row["relevant_files"]
            )
        return None

    def list_tasks(self, project_id: Optional[str] = None) -> List[Task]:
        conn = self._get_connection()
        cursor = conn.cursor()
        if project_id:
            cursor.execute("SELECT * FROM tasks WHERE project_id = ? ORDER BY created_at ASC;", (project_id,))
        else:
            cursor.execute("SELECT * FROM tasks ORDER BY created_at ASC;")
        rows = cursor.fetchall()
        conn.close()
        return [
            Task(
                id=row["id"],
                title=row["title"],
                description=row["description"],
                status=row["status"],
                assigned_agent=row["assigned_agent"],
                created_at=row["created_at"],
                updated_at=row["updated_at"],
                project_id=row["project_id"],
                relevant_files=row["relevant_files"]
            )
            for row in rows
        ]

    # --- Decision Persistence ---
    def save_decision(self, decision: Decision):
        # 1. Update JSON
        decisions = self._read_json("decisions.json", default=[])
        updated_decisions = []
        found = False
        for d in decisions:
            if d.get("id") == decision.id:
                updated_decisions.append(decision.to_dict())
                found = True
            else:
                updated_decisions.append(d)
        if not found:
            updated_decisions.append(decision.to_dict())
        self._write_json("decisions.json", updated_decisions)

        # 2. Update SQLite
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
        INSERT OR REPLACE INTO decisions (id, title, context, decision, consequences, created_at, project_id)
        VALUES (?, ?, ?, ?, ?, ?, ?);
        """, (
            decision.id,
            decision.title,
            decision.context,
            decision.decision,
            decision.consequences,
            decision.created_at,
            decision.project_id
        ))
        conn.commit()
        conn.close()

    def get_decision(self, decision_id: str) -> Optional[Decision]:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM decisions WHERE id = ?;", (decision_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return Decision(
                id=row["id"],
                title=row["title"],
                context=row["context"],
                decision=row["decision"],
                consequences=row["consequences"],
                created_at=row["created_at"],
                project_id=row["project_id"]
            )
        return None

    def list_decisions(self, project_id: Optional[str] = None) -> List[Decision]:
        conn = self._get_connection()
        cursor = conn.cursor()
        if project_id:
            cursor.execute("SELECT * FROM decisions WHERE project_id = ? ORDER BY created_at ASC;", (project_id,))
        else:
            cursor.execute("SELECT * FROM decisions ORDER BY created_at ASC;")
        rows = cursor.fetchall()
        conn.close()
        return [
            Decision(
                id=row["id"],
                title=row["title"],
                context=row["context"],
                decision=row["decision"],
                consequences=row["consequences"],
                created_at=row["created_at"],
                project_id=row["project_id"]
            )
            for row in rows
        ]

    # --- Event Persistence ---
    def save_event(self, event: Event):
        # 1. Update JSON
        events = self._read_json("events.json", default=[])
        events.append(event.to_dict())
        self._write_json("events.json", events)

        # 2. Update SQLite
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
        INSERT INTO events (event_id, timestamp, agent_name, action, target_type, target_id, project_id)
        VALUES (?, ?, ?, ?, ?, ?, ?);
        """, (
            event.event_id,
            event.timestamp,
            event.agent_name,
            event.action,
            event.target_type,
            event.target_id,
            event.project_id
        ))
        conn.commit()
        conn.close()

    def list_events(self, project_id: Optional[str] = None) -> List[Event]:
        conn = self._get_connection()
        cursor = conn.cursor()
        if project_id:
            cursor.execute("SELECT * FROM events WHERE project_id = ? ORDER BY timestamp ASC;", (project_id,))
        else:
            cursor.execute("SELECT * FROM events ORDER BY timestamp ASC;")
        rows = cursor.fetchall()
        conn.close()
        return [
            Event(
                event_id=row["event_id"],
                timestamp=row["timestamp"],
                agent_name=row["agent_name"],
                action=row["action"],
                target_type=row["target_type"],
                target_id=row["target_id"],
                project_id=row["project_id"]
            )
            for row in rows
        ]

    # --- Agent Registry Persistence ---
    def save_agent(self, agent: Agent):
        # 1. Update JSON
        agents = self._read_json("agents.json", default=[])
        updated_agents = []
        found = False
        for a in agents:
            if a.get("name") == agent.name:
                updated_agents.append(agent.to_dict())
                found = True
            else:
                updated_agents.append(a)
        if not found:
            updated_agents.append(agent.to_dict())
        self._write_json("agents.json", updated_agents)

        # 2. Update SQLite
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
        INSERT OR REPLACE INTO agents (name, description, role, status)
        VALUES (?, ?, ?, ?);
        """, (
            agent.name,
            agent.description,
            agent.role,
            agent.status
        ))
        conn.commit()
        conn.close()

    def get_agent(self, name: str) -> Optional[Agent]:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM agents WHERE name = ?;", (name,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return Agent(
                name=row["name"],
                description=row["description"],
                role=row["role"],
                status=row["status"]
            )
        return None

    def list_agents(self) -> List[Agent]:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM agents ORDER BY name ASC;")
        rows = cursor.fetchall()
        conn.close()
        return [
            Agent(
                name=row["name"],
                description=row["description"],
                role=row["role"],
                status=row["status"]
            )
            for row in rows
        ]

    # --- Handoff Persistence ---
    def save_handoff(self, handoff: Handoff) -> Handoff:
        # 1. Update JSON
        handoffs = self._read_json("handoffs.json", default=[])
        updated_handoffs = []
        found = False
        for h in handoffs:
            if h.get("handoff_id") == handoff.handoff_id:
                updated_handoffs.append(handoff.to_dict())
                found = True
            else:
                updated_handoffs.append(h)
        if not found:
            updated_handoffs.append(handoff.to_dict())
        self._write_json("handoffs.json", updated_handoffs)

        # 2. Update SQLite
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
        INSERT OR REPLACE INTO handoffs (
            handoff_id, project_id, session_id, created_at, what_was_done, files_changed, remains, risks,
            project_stage, completion_percentage, current_objective, recommended_next_action, critical_files,
            next_task_id, next_agent
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """, (
            handoff.handoff_id,
            handoff.project_id,
            handoff.session_id,
            handoff.created_at,
            handoff.what_was_done,
            handoff.files_changed,
            handoff.remains,
            handoff.risks,
            handoff.project_stage,
            handoff.completion_percentage,
            handoff.current_objective,
            handoff.recommended_next_action,
            handoff.critical_files,
            handoff.next_task_id,
            handoff.next_agent
        ))
        conn.commit()
        conn.close()
        return handoff

    def get_handoff(self, handoff_id: str) -> Optional[Handoff]:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM handoffs WHERE handoff_id = ?;", (handoff_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return Handoff(
                handoff_id=row["handoff_id"],
                project_id=row["project_id"],
                session_id=row["session_id"],
                created_at=row["created_at"],
                what_was_done=row["what_was_done"],
                files_changed=row["files_changed"],
                remains=row["remains"],
                risks=row["risks"],
                project_stage=row["project_stage"],
                completion_percentage=row["completion_percentage"],
                current_objective=row["current_objective"],
                recommended_next_action=row["recommended_next_action"],
                critical_files=row["critical_files"],
                next_task_id=row["next_task_id"],
                next_agent=row["next_agent"]
            )
        return None

    def list_handoffs(self, project_id: Optional[str] = None) -> List[Handoff]:
        conn = self._get_connection()
        cursor = conn.cursor()
        if project_id:
            cursor.execute("SELECT * FROM handoffs WHERE project_id = ? ORDER BY created_at ASC;", (project_id,))
        else:
            cursor.execute("SELECT * FROM handoffs ORDER BY created_at ASC;")
        rows = cursor.fetchall()
        conn.close()
        return [
            Handoff(
                handoff_id=row["handoff_id"],
                project_id=row["project_id"],
                session_id=row["session_id"],
                created_at=row["created_at"],
                what_was_done=row["what_was_done"],
                files_changed=row["files_changed"],
                remains=row["remains"],
                risks=row["risks"],
                project_stage=row["project_stage"],
                completion_percentage=row["completion_percentage"],
                current_objective=row["current_objective"],
                recommended_next_action=row["recommended_next_action"],
                critical_files=row["critical_files"],
                next_task_id=row["next_task_id"],
                next_agent=row["next_agent"]
            )
            for row in rows
        ]

    def get_latest_handoff(self, project_id: str) -> Optional[Handoff]:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM handoffs WHERE project_id = ? ORDER BY created_at DESC LIMIT 1;", (project_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return Handoff(
                handoff_id=row["handoff_id"],
                project_id=row["project_id"],
                session_id=row["session_id"],
                created_at=row["created_at"],
                what_was_done=row["what_was_done"],
                files_changed=row["files_changed"],
                remains=row["remains"],
                risks=row["risks"],
                project_stage=row["project_stage"],
                completion_percentage=row["completion_percentage"],
                current_objective=row["current_objective"],
                recommended_next_action=row["recommended_next_action"],
                critical_files=row["critical_files"],
                next_task_id=row["next_task_id"],
                next_agent=row["next_agent"]
            )
        return None
