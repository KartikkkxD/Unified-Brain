import os
import json
import sqlite3
from typing import List, Dict, Any, Optional
from core.models import Project, Session, Task, Decision, Event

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
            commit_hash TEXT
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
            updated_at TEXT
        );
        """)
        
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS decisions (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            context TEXT NOT NULL,
            decision TEXT NOT NULL,
            consequences TEXT,
            created_at TEXT
        );
        """)
        
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS events (
            event_id TEXT PRIMARY KEY,
            timestamp TEXT,
            agent_name TEXT NOT NULL,
            action TEXT NOT NULL,
            target_type TEXT NOT NULL,
            target_id TEXT NOT NULL
        );
        """)
        
        conn.commit()
        conn.close()

        # Rebuild SQLite cache from JSON if SQLite cache is empty
        # or if SQLite was just created/empty but JSON store has records.
        self._sync_db_from_json()

    def _sync_db_from_json(self):
        """Rebuilds the local SQLite db cache from the git-tracked JSON files."""
        # Read JSON files
        project_data = self._read_json("project.json")
        sessions_data = self._read_json("sessions.json", default=[])
        tasks_data = self._read_json("tasks.json", default=[])
        decisions_data = self._read_json("decisions.json", default=[])
        events_data = self._read_json("events.json", default=[])

        conn = self._get_connection()
        cursor = conn.cursor()

        # Clear existing records to avoid duplicate keys/inconsistencies during sync
        cursor.execute("DELETE FROM project;")
        cursor.execute("DELETE FROM sessions;")
        cursor.execute("DELETE FROM tasks;")
        cursor.execute("DELETE FROM decisions;")
        cursor.execute("DELETE FROM events;")

        if project_data:
            cursor.execute("""
            INSERT INTO project (project_id, name, description, goal, current_phase, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                project_data.get("project_id"),
                project_data.get("name"),
                project_data.get("description"),
                project_data.get("goal"),
                project_data.get("current_phase"),
                project_data.get("status"),
                project_data.get("created_at"),
                project_data.get("updated_at")
            ))

        for session in sessions_data:
            cursor.execute("""
            INSERT INTO sessions (id, agent_name, start_time, end_time, goal, summary, status, commit_hash)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                session.get("id"),
                session.get("agent_name"),
                session.get("start_time"),
                session.get("end_time"),
                session.get("goal"),
                session.get("summary"),
                session.get("status"),
                session.get("commit_hash")
            ))

        for task in tasks_data:
            cursor.execute("""
            INSERT INTO tasks (id, title, description, status, assigned_agent, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?);
            """, (
                task.get("id"),
                task.get("title"),
                task.get("description"),
                task.get("status"),
                task.get("assigned_agent"),
                task.get("created_at"),
                task.get("updated_at")
            ))

        for dec in decisions_data:
            cursor.execute("""
            INSERT INTO decisions (id, title, context, decision, consequences, created_at)
            VALUES (?, ?, ?, ?, ?, ?);
            """, (
                dec.get("id"),
                dec.get("title"),
                dec.get("context"),
                dec.get("decision"),
                dec.get("consequences"),
                dec.get("created_at")
            ))

        for evt in events_data:
            cursor.execute("""
            INSERT INTO events (event_id, timestamp, agent_name, action, target_type, target_id)
            VALUES (?, ?, ?, ?, ?, ?);
            """, (
                evt.get("event_id"),
                evt.get("timestamp"),
                evt.get("agent_name"),
                evt.get("action"),
                evt.get("target_type"),
                evt.get("target_id")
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
        self._write_json("project.json", project.to_dict())
        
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

    def get_project(self) -> Optional[Project]:
        conn = self._get_connection()
        cursor = conn.cursor()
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
            INSERT INTO sessions (id, agent_name, start_time, end_time, goal, summary, status, commit_hash)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                session.id,
                session.agent_name,
                session.start_time,
                session.end_time,
                session.goal,
                session.summary,
                session.status,
                session.commit_hash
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
            INSERT OR REPLACE INTO sessions (id, agent_name, start_time, end_time, goal, summary, status, commit_hash)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                session.id,
                session.agent_name,
                session.start_time,
                session.end_time,
                session.goal,
                session.summary,
                session.status,
                session.commit_hash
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
                commit_hash=row["commit_hash"]
            )
        return None

    def get_active_session(self) -> Optional[Session]:
        conn = self._get_connection()
        cursor = conn.cursor()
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
                commit_hash=row["commit_hash"]
            )
        return None

    def list_sessions(self) -> List[Session]:
        conn = self._get_connection()
        cursor = conn.cursor()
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
                commit_hash=row["commit_hash"]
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
        INSERT OR REPLACE INTO tasks (id, title, description, status, assigned_agent, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?);
        """, (
            task.id,
            task.title,
            task.description,
            task.status,
            task.assigned_agent,
            task.created_at,
            task.updated_at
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
                updated_at=row["updated_at"]
            )
        return None

    def list_tasks(self) -> List[Task]:
        conn = self._get_connection()
        cursor = conn.cursor()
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
                updated_at=row["updated_at"]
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
        INSERT OR REPLACE INTO decisions (id, title, context, decision, consequences, created_at)
        VALUES (?, ?, ?, ?, ?, ?);
        """, (
            decision.id,
            decision.title,
            decision.context,
            decision.decision,
            decision.consequences,
            decision.created_at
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
                created_at=row["created_at"]
            )
        return None

    def list_decisions(self) -> List[Decision]:
        conn = self._get_connection()
        cursor = conn.cursor()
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
                created_at=row["created_at"]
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
        INSERT INTO events (event_id, timestamp, agent_name, action, target_type, target_id)
        VALUES (?, ?, ?, ?, ?, ?);
        """, (
            event.event_id,
            event.timestamp,
            event.agent_name,
            event.action,
            event.target_type,
            event.target_id
        ))
        conn.commit()
        conn.close()

    def list_events(self) -> List[Event]:
        conn = self._get_connection()
        cursor = conn.cursor()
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
                target_id=row["target_id"]
            )
            for row in rows
        ]
