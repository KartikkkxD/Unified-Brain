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


if __name__ == "__main__":
    unittest.main()
