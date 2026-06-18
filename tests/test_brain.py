import os
import shutil
import unittest
from core.api import Brain
from core.models import Project, Session, Task, Decision, Event

class TestBrain(unittest.TestCase):
    def setUp(self):
        # Create a test workspace within the main workspace to keep it isolated
        self.test_workspace = os.path.join(os.getcwd(), "test_workspace")
        if os.path.exists(self.test_workspace):
            shutil.rmtree(self.test_workspace)
        os.makedirs(self.test_workspace, exist_ok=True)
        self.brain = Brain(self.test_workspace)

    def tearDown(self):
        if os.path.exists(self.test_workspace):
            shutil.rmtree(self.test_workspace)

    def test_project_init(self):
        proj = self.brain.init_project(
            name="Test Project",
            description="Testing Unified Brain",
            goal="Ensure schemas work"
        )
        self.assertEqual(proj.name, "Test Project")
        self.assertEqual(proj.goal, "Ensure schemas work")
        self.assertEqual(proj.status, "active")

        # Verify SQL retrieve
        retrieved = self.brain.get_project()
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.name, "Test Project")

        # Verify Event Logged
        events = self.brain.get_events()
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].action, "create")
        self.assertEqual(events[0].target_type, "project")

    def test_sessions(self):
        self.brain.init_project("Test", "Desc", "Goal")
        
        # Start session
        session = self.brain.start_session("AgentTest", "Write tests")
        self.assertEqual(session.agent_name, "AgentTest")
        self.assertEqual(session.status, "running")

        # Start second session (should auto-terminate first one as incomplete)
        session2 = self.brain.start_session("AgentTest2", "Refactor tests")
        self.assertEqual(session2.id, 2)
        
        # Verify first session is ended as incomplete
        first_session = self.brain.storage.get_session(1)
        self.assertEqual(first_session.status, "incomplete")

        # End active session
        ended = self.brain.end_session("success", "Completed refactoring")
        self.assertEqual(ended.status, "success")
        self.assertEqual(ended.summary, "Completed refactoring")

        events = self.brain.get_events()
        # Events: 1 project create, 1 start session 1, 1 end incomplete session 1, 1 start session 2, 1 end session 2
        self.assertEqual(len(events), 5)

    def test_tasks(self):
        self.brain.init_project("Test", "Desc", "Goal")
        self.brain.start_session("AgentA", "Task testing")

        # Add task
        task = self.brain.create_task("Implement CLI", "Create argparse CLI")
        self.assertEqual(task.status, "todo")
        self.assertIsNone(task.assigned_agent)

        # Update task
        updated = self.brain.update_task(task.id, status="in_progress", assigned_agent="AgentA")
        self.assertEqual(updated.status, "in_progress")
        self.assertEqual(updated.assigned_agent, "AgentA")

        # Verify retrieved list
        tasks = self.brain.get_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0].id, task.id)

    def test_decisions(self):
        self.brain.init_project("Test", "Desc", "Goal")
        self.brain.start_session("AgentA", "ADR testing")

        # Add decision
        dec = self.brain.add_decision(
            title="Use SQLite",
            context="Need query capability",
            decision="Use SQLite with JSON files",
            consequences="Prevents merge conflicts while retaining SQL query power"
        )
        self.assertEqual(dec.title, "Use SQLite")

        decs = self.brain.get_decisions()
        self.assertEqual(len(decs), 1)
        self.assertEqual(decs[0].id, dec.id)

    def test_db_rebuild_from_json(self):
        # 1. Setup initial state
        self.brain.init_project("Test Rebuild", "Desc", "Goal")
        self.brain.start_session("Rebuilder", "Test cold restart")
        self.brain.create_task("Rebuild task", "Test SQLite reconstruction")
        self.brain.add_decision("Rebuild decision", "Ctx", "Dec")
        self.brain.end_session("success", "Everything written")

        # Verify DB is populated
        self.assertIsNotNone(self.brain.get_project())
        self.assertEqual(len(self.brain.get_tasks()), 1)

        # 2. Simulate cold startup by deleting SQLite file
        db_path = self.brain.storage.db_path
        self.assertTrue(os.path.exists(db_path))
        os.remove(db_path)
        self.assertFalse(os.path.exists(db_path))

        # 3. Instantiate new Brain object, which should auto-rebuild DB from JSON
        new_brain = Brain(self.test_workspace)
        
        # Verify state is fully restored
        project = new_brain.get_project()
        self.assertIsNotNone(project)
        self.assertEqual(project.name, "Test Rebuild")
        
        tasks = new_brain.get_tasks()
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0].title, "Rebuild task")

        decisions = new_brain.get_decisions()
        self.assertEqual(len(decisions), 1)
        self.assertEqual(decisions[0].title, "Rebuild decision")

        events = new_brain.get_events()
        self.assertTrue(len(events) > 0)

if __name__ == "__main__":
    unittest.main()
