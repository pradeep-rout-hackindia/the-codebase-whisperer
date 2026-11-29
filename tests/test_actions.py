import json
import os
import unittest
from unittest import mock

from mcp.server.mcpserver import MCPServer

import actions

from .helpers import temporary_folder

DRAFT = {"kind": "issue", "title": "T", "body": "B"}


class ApprovalTests(unittest.TestCase):
    def setUp(self):
        patch = mock.patch.dict(os.environ, {"GITHUB_TARGET_REPO": "me/demo"})
        patch.start()
        self.addCleanup(patch.stop)
        self.calls = []
        server = MCPServer("fake")

        @server.tool()
        def issue_write(method: str, owner: str, repo: str, title: str, body: str) -> str:
            self.calls.append(title)
            return "created"

        self.server = server
        self.plan = actions.make_plan(DRAFT)

    def run_plan(self, plan, approval):
        with temporary_folder():
            return actions.execute(plan, approval, server=actions.Client(self.server))

    def test_approved_plan_runs(self):
        self.run_plan(self.plan, actions.fingerprint(self.plan))
        self.assertEqual(self.calls, ["T"])

    def test_nothing_runs_without_matching_approval(self):
        edited = actions.make_plan({**DRAFT, "title": "changed"})
        for plan, approval in ((self.plan, ""), (edited, actions.fingerprint(self.plan))):
            with self.assertRaises(PermissionError):
                self.run_plan(plan, approval)
        self.assertEqual(self.calls, [])

    def test_other_repository_and_tools_are_blocked(self):
        other = json.loads(json.dumps(self.plan))
        other[0]["args"]["repo"] = "other"
        merge = [{"tool": "merge_pull_request", "args": {"owner": "me", "repo": "demo"}}]
        for plan in (other, merge):
            with self.assertRaises(PermissionError):
                self.run_plan(plan, actions.fingerprint(plan))
        self.assertEqual(self.calls, [])
