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

    def test_approved_plan_passes_runtime_token_to_connection(self):
        client = actions.Client(self.server)
        with mock.patch.object(actions, "connect", return_value=client) as connect:
            with temporary_folder():
                actions.execute(
                    self.plan, actions.fingerprint(self.plan), token="runtime")

        connect.assert_called_once_with(token="runtime")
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


class GitHubTokenTests(unittest.TestCase):
    def test_explicit_token_is_used_for_mcp_authorization(self):
        transport = object()
        with mock.patch.dict(os.environ, {"GITHUB_MCP_TOKEN": "configured"}):
            with mock.patch.object(actions.httpx2, "AsyncClient") as http_client:
                with mock.patch.object(
                        actions, "streamable_http_client",
                        return_value=transport) as make_transport:
                    with mock.patch.object(actions, "Client") as make_client:
                        result = actions.connect("entered-token")

        http_client.assert_called_once_with(
            headers={"Authorization": "Bearer entered-token"}, timeout=60)
        make_transport.assert_called_once_with(
            actions.MCP_URL, http_client=http_client.return_value)
        make_client.assert_called_once_with(transport)
        self.assertIs(result, make_client.return_value)

    def test_mcp_connection_requires_a_token(self):
        with mock.patch.dict(os.environ, {"GITHUB_MCP_TOKEN": ""}):
            with self.assertRaisesRegex(ValueError, "Enter a GitHub token"):
                actions.connect()
