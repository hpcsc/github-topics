import json
import os
import tempfile
import unittest

import sync_plan


class SyncPlanTests(unittest.TestCase):
    def test_normalize_topics_sorts_and_dedupes(self):
        self.assertEqual(sync_plan.normalize_topics(["z", "a", "a"]), ["a", "z"])

    def test_load_assignments_reads_owner_and_assignments(self):
        with tempfile.NamedTemporaryFile("w", delete=False) as f:
            json.dump({"owner": "octo", "assignments": {"repo": ["tool"]}}, f)
            path = f.name
        self.addCleanup(lambda: os.unlink(path))

        owner, assignments = sync_plan.load_assignments(path)

        self.assertEqual(owner, "octo")
        self.assertEqual(assignments, {"repo": ["tool"]})

    def test_plan_sync_reports_change(self):
        plan = sync_plan.plan_sync({"repo": ["tool"]}, {"repo": ["old"]})
        self.assertEqual(plan["unchanged"], 0)
        self.assertEqual(plan["changes"], [{"name": "repo", "current": ["old"], "wanted": ["tool"]}])

    def test_plan_sync_unchanged(self):
        plan = sync_plan.plan_sync({"repo": ["tool"]}, {"repo": ["tool"]})
        self.assertEqual(plan["unchanged"], 1)
        self.assertEqual(plan["changes"], [])

    def test_plan_sync_missing_current_reports_error(self):
        plan = sync_plan.plan_sync({"repo": ["tool"]}, {})
        self.assertEqual(plan["changes"], [])
        self.assertEqual(plan["errors"][0]["name"], "repo")

    def test_plan_sync_only_filters_repo(self):
        plan = sync_plan.plan_sync({"a": ["tool"], "b": ["x"]}, {"a": ["tool"], "b": ["y"]}, only="a")
        self.assertEqual(plan["unchanged"], 1)
        self.assertEqual(plan["changes"], [])

    def test_list_repos_sorts_and_filters(self):
        repos = sync_plan.list_repos({"b": [], "a": [], "c": []}, only="b")
        self.assertEqual(repos, ["b"])
        self.assertEqual(sync_plan.list_repos({"b": [], "a": []}), ["a", "b"])

    def test_record_current_writes_map(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "current.json")
            sync_plan.record_current(path, "a", "tool,app")
            sync_plan.record_current(path, "b", "")
            sync_plan.record_current(path, "c", "__ERROR__")
            with open(path) as f:
                data = json.load(f)
        self.assertEqual(data["a"], ["tool", "app"])
        self.assertEqual(data["b"], [])
        self.assertIsNone(data["c"])

    def test_render_plan_text(self):
        plan = {"changes": [{"name": "r", "current": ["old"], "wanted": ["new"]}], "unchanged": 0, "errors": []}
        text = sync_plan.render_plan(plan)
        self.assertIn("r", text)
        self.assertIn("would change", text)

    def test_apply_list(self):
        plan = {"changes": [{"name": "r", "current": [], "wanted": ["a", "b"]}]}
        self.assertEqual(sync_plan.apply_list(plan), ["r\ta,b"])


if __name__ == "__main__":
    unittest.main()
