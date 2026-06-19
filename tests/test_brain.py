import os
import shutil
import unittest
from core.api import Brain
from core.models import Project, Session, Task, Decision, Event, Agent, Handoff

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

        projects = self.brain.get_projects()
        self.assertEqual(len(projects), 1)
        self.assertEqual(projects[0].project_id, proj.project_id)

        # Verify Event Logged
        events = self.brain.get_events()
        self.assertEqual(len(events), 2)  # project create + set_active project event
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
        # Events: 1 project create, 1 set_active, 1 start session 1, 1 end incomplete session 1, 1 start session 2, 1 end session 2, 1 create handoff
        self.assertEqual(len(events), 7)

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

    # --- v0.2 Tests ---
    def test_active_project_management(self):
        # Starts with None
        self.assertIsNone(self.brain.get_active_project())

        # Set active project
        self.brain.set_active_project("PRJ-12345")
        self.assertEqual(self.brain.get_active_project(), "PRJ-12345")

        # Persistence check
        new_brain = Brain(self.test_workspace)
        self.assertEqual(new_brain.get_active_project(), "PRJ-12345")

    def test_empty_boot_state(self):
        # When project is not initialized
        empty_briefing = self.brain.generate_boot_context()
        self.assertIn("PROJECT:\nNone", empty_briefing)
        self.assertIn("CURRENT STATUS:\nProject memory is not initialized in this workspace.", empty_briefing)
        self.assertIn("RECOMMENDED NEXT ACTION:\nRun 'python brain.py init'", empty_briefing)

    def test_boot_and_prioritization_rules(self):
        # 1. Initialize project
        self.brain.init_project("TestProj", "TestDesc", "BootGoal", "PRJ-TEST")
        self.assertEqual(self.brain.get_active_project(), "PRJ-TEST")

        # Priority 4: planning fallback (No tasks exist yet)
        briefing = self.brain.generate_boot_context()
        self.assertIn("PROJECT:\nTestProj", briefing)
        self.assertIn("GOAL:\nBootGoal", briefing)
        self.assertIn("ACTIVE SESSION:\nNone", briefing)
        self.assertIn("NEXT PRIORITY TASK:\nNone", briefing)
        self.assertIn("RECOMMENDED NEXT ACTION:\nDefine the first tasks for project 'TestProj' using 'python brain.py task add'.", briefing)

        # Priority 3: Oldest Todo Task
        # Add todo task 1
        t1 = self.brain.create_task("Task 1", "First Todo")
        # Add todo task 2
        t2 = self.brain.create_task("Task 2", "Second Todo")

        briefing = self.brain.generate_boot_context()
        self.assertIn(f"NEXT PRIORITY TASK:\n{t1.id}: Task 1 (todo)", briefing)
        self.assertIn(f"RECOMMENDED NEXT ACTION:\nStart working on task {t1.id}: Task 1", briefing)

        # Priority 2: In-Progress Task (higher than todo)
        # Mark Task 2 as in_progress
        self.brain.update_task(t2.id, status="in_progress")
        briefing = self.brain.generate_boot_context()
        self.assertIn(f"NEXT PRIORITY TASK:\n{t2.id}: Task 2 (in_progress)", briefing)
        self.assertIn(f"RECOMMENDED NEXT ACTION:\nContinue working on task {t2.id}: Task 2", briefing)

        # Priority 1: Blocked Task (higher than in-progress or todo)
        # Mark Task 1 as blocked
        self.brain.update_task(t1.id, status="blocked")
        briefing = self.brain.generate_boot_context()
        self.assertIn(f"NEXT PRIORITY TASK:\n{t1.id}: Task 1 (blocked)", briefing)
        self.assertIn(f"RECOMMENDED NEXT ACTION:\nResolve blocker on task {t1.id}: Task 1", briefing)

        # Priority 4: Project planning work (only completed tasks remain)
        self.brain.update_task(t1.id, status="completed")
        self.brain.update_task(t2.id, status="completed")
        briefing = self.brain.generate_boot_context()
        self.assertIn("NEXT PRIORITY TASK:\nNone", briefing)
        self.assertIn("RECOMMENDED NEXT ACTION:\nProject planning work: Define new tasks and milestones for the current phase.", briefing)

    def test_project_isolation_data_separation(self):
        # Initialize Project A
        proj_a = self.brain.init_project("Project A", "Description A", "Goal A", "PRJ-A")
        
        # Add data for Project A
        session_a = self.brain.start_session("Agent A", "Goal A Session")
        task_a = self.brain.create_task("Task A", "Desc A", "TSK-A")
        dec_a = self.brain.add_decision("Dec A", "Context A", "Decision A", "Consequences A", "DEC-A")
        self.brain.end_session("success", "Done A")
        
        # Initialize Project B
        proj_b = self.brain.init_project("Project B", "Description B", "Goal B", "PRJ-B")
        
        # Add data for Project B
        session_b = self.brain.start_session("Agent B", "Goal B Session")
        task_b = self.brain.create_task("Task B", "Desc B", "TSK-B")
        dec_b = self.brain.add_decision("Dec B", "Context B", "Decision B", "Consequences B", "DEC-B")
        self.brain.end_session("success", "Done B")
        
        # Verify isolation when Project A is active
        self.brain.set_active_project("PRJ-A")
        self.assertEqual(self.brain.get_active_project(), "PRJ-A")
        
        tasks_a_list = self.brain.get_tasks()
        self.assertEqual(len(tasks_a_list), 1)
        self.assertEqual(tasks_a_list[0].id, "TSK-A")
        
        decs_a_list = self.brain.get_decisions()
        self.assertEqual(len(decs_a_list), 1)
        self.assertEqual(decs_a_list[0].id, "DEC-A")
        
        sessions_a_list = self.brain.get_sessions()
        self.assertEqual(len(sessions_a_list), 1)
        self.assertEqual(sessions_a_list[0].agent_name, "Agent A")
        
        events_a = self.brain.get_events()
        for evt in events_a:
            self.assertEqual(evt.project_id, "PRJ-A")

        # Verify isolation when Project B is active
        self.brain.set_active_project("PRJ-B")
        self.assertEqual(self.brain.get_active_project(), "PRJ-B")
        
        tasks_b_list = self.brain.get_tasks()
        self.assertEqual(len(tasks_b_list), 1)
        self.assertEqual(tasks_b_list[0].id, "TSK-B")
        
        decs_b_list = self.brain.get_decisions()
        self.assertEqual(len(decs_b_list), 1)
        self.assertEqual(decs_b_list[0].id, "DEC-B")
        
        sessions_b_list = self.brain.get_sessions()
        self.assertEqual(len(sessions_b_list), 1)
        self.assertEqual(sessions_b_list[0].agent_name, "Agent B")
        
        events_b = self.brain.get_events()
        for evt in events_b:
            self.assertEqual(evt.project_id, "PRJ-B")

    def test_task_scoped_context(self):
        self.brain.init_project("Test Project", "Testing Context", "Achieve MVP", "PRJ-TEST")
        # Add decision to verify it shows in RELATED DECISIONS
        self.brain.add_decision("Use Python stdlib", "Background context", "Use standard libraries only", "No deps", "DEC-STDLIB")
        
        # Create task with files
        task = self.brain.create_task(
            title="Implement isolation",
            description="Isolate all entities",
            task_id="TSK-ISO",
            relevant_files="core/storage.py,core/api.py"
        )
        
        context = self.brain.generate_task_context("TSK-ISO")
        
        # Verify task details
        self.assertIn("TASK:\nTSK-ISO", context)
        self.assertIn("TITLE:\nImplement isolation", context)
        self.assertIn("DESCRIPTION:\nIsolate all entities", context)
        self.assertIn("STATUS:\ntodo", context)
        
        # Verify project info
        self.assertIn("PROJECT:\nTest Project (Goal: Achieve MVP)", context)
        
        # Verify related decisions
        self.assertIn("RELATED DECISIONS:\n- DEC-STDLIB: Use Python stdlib", context)
        
        # Verify relevant files
        self.assertIn("RELEVANT FILES:\n- core/storage.py\n- core/api.py", context)
        
        # Verify recommended action
        self.assertIn("RECOMMENDED ACTION:\nStart working on task TSK-ISO: Implement isolation", context)

    def test_boot_integration_with_task_context(self):
        self.brain.init_project("Boot Project", "Desc", "Goal", "PRJ-BOOT")
        task = self.brain.create_task("Coding task", "Write code", "TSK-CODE")
        
        # Task is in todo status: boot context should NOT have task-context command
        briefing = self.brain.generate_boot_context()
        self.assertNotIn("TASK CONTEXT:", briefing)
        self.assertNotIn("python3 brain.py task-context", briefing)
        
        # Mark task as in_progress
        self.brain.update_task("TSK-CODE", status="in_progress")
        briefing = self.brain.generate_boot_context()
        self.assertIn("TASK CONTEXT:", briefing)
        self.assertIn("python3 brain.py task-context TSK-CODE", briefing)

    def test_agent_registry(self):
        # Starts with default seeded agents
        agents = self.brain.get_agents()
        self.assertEqual(len(agents), 3)
        self.assertEqual(agents[0].name, "Antigravity")
        self.assertEqual(agents[1].name, "Codex")
        self.assertEqual(agents[2].name, "GPT")

        # Save a new agent
        agent = self.brain.save_agent("Gemini", "Google agent", "Assistant", "active")
        self.assertEqual(agent.name, "Gemini")
        self.assertEqual(agent.role, "Assistant")

        # Verify SQL retrieve
        retrieved = self.brain.storage.get_agent("Gemini")
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.description, "Google agent")

        # Verify listing
        agents = self.brain.get_agents()
        self.assertEqual(len(agents), 4)

    def test_handoff_system(self):
        self.brain.init_project("Handoff Project", "Handoff Testing", "Achieve persistent continuity", "PRJ-HANDOFF")
        session = self.brain.start_session("Antigravity", "Work on handoffs")
        self.brain.create_task("T1", "Task one", "TSK-1")
        self.brain.create_task("T2", "Task two", "TSK-2")

        # 1. End session and verify auto-handoff generation
        self.brain.end_session("success", "Implemented the core handoff storage and API")
        
        # Verify latest handoff
        latest = self.brain.get_latest_handoff("PRJ-HANDOFF")
        self.assertIsNotNone(latest)
        self.assertEqual(latest.session_id, session.id)
        self.assertEqual(latest.project_stage, "MVP")
        self.assertEqual(latest.completion_percentage, 0) # 0 completed tasks
        self.assertEqual(latest.what_was_done, "Implemented the core handoff storage and API")
        self.assertIn("TSK-1: T1", latest.remains)
        self.assertEqual(latest.recommended_next_action, "Start working on task TSK-1: T1")

        # 2. Add another manual handoff
        h = self.brain.add_handoff(
            project_id="PRJ-HANDOFF",
            session_id=session.id,
            what_was_done="Completed handoffs manually",
            files_changed="core/api.py,core/storage.py",
            remains="UI features",
            risks="None",
            project_stage="Beta",
            completion_percentage=80,
            current_objective="Complete beta",
            recommended_next_action="Implement React",
            critical_files="src/App.tsx",
            next_task_id="TSK-2",
            next_agent="Codex"
        )
        self.assertEqual(h.project_stage, "Beta")
        self.assertEqual(h.completion_percentage, 80)

        # 3. Verify list retrieves both
        handoffs = self.brain.get_handoffs("PRJ-HANDOFF")
        self.assertEqual(len(handoffs), 2)

if __name__ == "__main__":
    unittest.main()
