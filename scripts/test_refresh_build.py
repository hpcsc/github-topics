import json
import os
import tempfile
import unittest

import refresh_build


class RefreshBuildTests(unittest.TestCase):
    def test_load_state_returns_default_when_missing(self):
        state = refresh_build.load_state("/nope/topics.json", "octo")
        self.assertEqual(state["owner"], "octo")
        self.assertEqual(state["assignments"], {})

    def test_merge_repos_preserves_existing_assignments_and_adds_new(self):
        state = {
            "version": 1,
            "owner": "octo",
            "topics": ["tool"],
            "assignments": {"existing": ["tool"]},
        }
        repos_raw = [
            {
                "name": "existing",
                "description": "old",
                "isPrivate": False,
                "isFork": False,
                "primaryLanguage": {"name": "Go"},
                "url": "https://github.com/octo/existing",
                "repositoryTopics": [{"name": "ignored"}],
            },
            {
                "name": "new",
                "description": "new repo",
                "isPrivate": True,
                "isFork": False,
                "primaryLanguage": {"name": "Python"},
                "url": "https://github.com/octo/new",
                "repositoryTopics": [{"name": "playground"}],
            },
        ]

        new_state, repos = refresh_build.merge_repos(state, repos_raw, "octo")

        self.assertEqual(new_state["assignments"]["existing"], ["tool"])
        self.assertEqual(new_state["assignments"]["new"], ["playground"])
        self.assertIn("playground", new_state["topics"])
        self.assertEqual(repos[1]["private"], True)
        self.assertEqual(repos[1]["lang"], "Python")

    def test_build_html_replaces_payload(self):
        template = "before\nconst EMBEDDED = __DATA__;\nconst STORAGE_KEY\nafter"
        payload = {"topics": ["tool"], "repos": []}
        html = refresh_build.build_html(template, payload)
        self.assertIn('"topics": ["tool"]', html)
        self.assertNotIn("__DATA__", html)

    def test_refresh_writes_state_and_html(self):
        with tempfile.TemporaryDirectory() as d:
            topics_path = os.path.join(d, "topics.json")
            template_path = os.path.join(d, "index.template.html")
            out_path = os.path.join(d, "index.html")
            with open(topics_path, "w") as f:
                json.dump({"version": 1, "owner": "octo", "topics": [], "assignments": {"a": ["tool"]}}, f)
            with open(template_path, "w") as f:
                f.write("X\nconst EMBEDDED = __DATA__;\nconst STORAGE_KEY\nY")

            repos_raw = [
                {
                    "name": "a",
                    "description": "",
                    "isPrivate": False,
                    "isFork": False,
                    "primaryLanguage": None,
                    "url": "https://github.com/octo/a",
                    "repositoryTopics": [],
                },
                {
                    "name": "b",
                    "description": "b",
                    "isPrivate": False,
                    "isFork": False,
                    "primaryLanguage": {"name": "Go"},
                    "url": "https://github.com/octo/b",
                    "repositoryTopics": [],
                },
            ]

            summary = refresh_build.refresh(topics_path, template_path, out_path, "octo", repos_raw)

            self.assertEqual(summary["repos"], 2)
            with open(topics_path) as f:
                state = json.load(f)
            self.assertEqual(state["assignments"]["a"], ["tool"])
            self.assertEqual(state["assignments"]["b"], [])
            with open(out_path) as f:
                html = f.read()
            self.assertIn('"name": "b"', html)


if __name__ == "__main__":
    unittest.main()
