import os
import shutil
import tempfile
import unittest
from unittest.mock import patch

from core.api import Brain
from ui.brain_adapter import handle_request


class TestUiAdapter(unittest.TestCase):
    def setUp(self):
        self.test_workspace = tempfile.mkdtemp(prefix="unified-brain-ui-")
        self.brain = Brain(self.test_workspace)
        self.project_a = self.brain.init_project(
            "Adapter Project A",
            "Adapter test project",
            "Verify the UI adapter",
            "PRJ-ADAPTER-A"
        )
        self.brain.create_task(
            "Adapter task",
            "Exercise task context from the UI adapter",
            "TSK-ADAPTER"
        )
        self.brain.add_decision(
            "Adapter decision",
            "The UI needs a thin local bridge",
            "Delegate all business logic to Brain",
            "Keeps React as a view layer",
            "DEC-ADAPTER"
        )
        self.project_b = self.brain.init_project(
            "Adapter Project B",
            "Second adapter test project",
            "Verify project switching",
            "PRJ-ADAPTER-B"
        )

    def tearDown(self):
        shutil.rmtree(self.test_workspace)

    def call_adapter(self, request):
        with patch.dict(os.environ, {"UNIFIED_BRAIN_WORKSPACE": self.test_workspace}):
            return handle_request(request)

    def test_snapshot_and_mutations_delegate_to_brain(self):
        snapshot = self.call_adapter({"action": "snapshot"})
        self.assertEqual(snapshot["activeProjectId"], "PRJ-ADAPTER-B")
        self.assertEqual(len(snapshot["projects"]), 2)
        self.assertEqual(snapshot["project"]["name"], "Adapter Project B")

        switched = self.call_adapter({
            "action": "set_active_project",
            "params": {"projectId": "PRJ-ADAPTER-A"}
        })
        self.assertEqual(switched["activeProjectId"], "PRJ-ADAPTER-A")
        self.assertEqual(switched["project"]["name"], "Adapter Project A")
        self.assertEqual(switched["tasks"][0]["id"], "TSK-ADAPTER")

        created = self.call_adapter({
            "action": "create_task",
            "params": {
                "title": "Created through adapter",
                "description": "Uses Brain.create_task",
                "relevantFiles": "src/App.tsx"
            }
        })
        self.assertEqual(len(created["tasks"]), 2)
        created_task = [task for task in created["tasks"] if task["title"] == "Created through adapter"][0]
        self.assertEqual(created_task["status"], "todo")
        self.assertEqual(created_task["relevant_files"], "src/App.tsx")

        updated = self.call_adapter({
            "action": "update_task",
            "params": {"id": created_task["id"], "status": "in_progress"}
        })
        updated_task = [task for task in updated["tasks"] if task["id"] == created_task["id"]][0]
        self.assertEqual(updated_task["status"], "in_progress")

        boot = self.call_adapter({"action": "boot_context"})
        self.assertIn("PROJECT:\nAdapter Project A", boot["output"])
        self.assertIn("RECOMMENDED NEXT ACTION:", boot["output"])

        task_context = self.call_adapter({
            "action": "task_context",
            "params": {"taskId": "TSK-ADAPTER"}
        })
        self.assertIn("TASK:\nTSK-ADAPTER", task_context["output"])
        self.assertIn("RELATED DECISIONS:\n- DEC-ADAPTER: Adapter decision", task_context["output"])

    def test_new_stabilization_actions(self):
        # 1. create_project
        snapshot = self.call_adapter({
            "action": "create_project",
            "params": {
                "name": "New Test Project",
                "description": "Description of new test project",
                "goal": "Goal of new test project"
            }
        })
        self.assertEqual(snapshot["project"]["name"], "New Test Project")
        self.assertEqual(snapshot["project"]["goal"], "Goal of new test project")

        # 2. start_session
        snapshot = self.call_adapter({
            "action": "start_session",
            "params": {
                "agentName": "Test Agent",
                "goal": "Complete the stabilization phase"
            }
        })
        self.assertIsNotNone(snapshot["activeSession"])
        self.assertEqual(snapshot["activeSession"]["agent_name"], "Test Agent")
        self.assertEqual(snapshot["activeSession"]["goal"], "Complete the stabilization phase")
        self.assertEqual(snapshot["activeSession"]["status"], "running")

        # 3. end_session
        snapshot = self.call_adapter({
            "action": "end_session",
            "params": {
                "status": "success",
                "summary": "Everything passes and builds correctly"
            }
        })
        self.assertIsNone(snapshot["activeSession"])
        self.assertEqual(snapshot["sessions"][0]["status"], "success")
        self.assertEqual(snapshot["sessions"][0]["summary"], "Everything passes and builds correctly")

        # 4. create_decision
        snapshot = self.call_adapter({
            "action": "create_decision",
            "params": {
                "title": "Decide on modals",
                "context": "Need simple, inline modal components",
                "decision": "Use standard Tailwind flex/backdrop layouts",
                "consequences": "Allows fully self-contained styling"
            }
        })
        self.assertEqual(snapshot["decisions"][0]["title"], "Decide on modals")
        self.assertEqual(snapshot["decisions"][0]["context"], "Need simple, inline modal components")

        # 5. update_task with extended fields
        task = self.brain.create_task("T", "D", "TSK-EDIT-ME")
        snapshot = self.call_adapter({
            "action": "update_task",
            "params": {
                "id": "TSK-EDIT-ME",
                "title": "Edited Task Title",
                "description": "Edited Task Description",
                "assignedAgent": "Antigravity",
                "relevantFiles": "src/App.tsx,src/styles.css"
            }
        })
        updated_task = [t for t in snapshot["tasks"] if t["id"] == "TSK-EDIT-ME"][0]
        self.assertEqual(updated_task["title"], "Edited Task Title")
        self.assertEqual(updated_task["description"], "Edited Task Description")
        self.assertEqual(updated_task["assigned_agent"], "Antigravity")
        self.assertEqual(updated_task["relevant_files"], "src/App.tsx,src/styles.css")

        # 6. create_agent and verify list in snapshot
        snapshot = self.call_adapter({
            "action": "create_agent",
            "params": {
                "name": "Gemini",
                "description": "Google Gemini model",
                "role": "Assistant",
                "status": "active"
            }
        })
        self.assertEqual(len(snapshot["agents"]), 4)
        gemini_agent = [a for a in snapshot["agents"] if a["name"] == "Gemini"][0]
        self.assertEqual(gemini_agent["role"], "Assistant")


if __name__ == "__main__":
    unittest.main()
