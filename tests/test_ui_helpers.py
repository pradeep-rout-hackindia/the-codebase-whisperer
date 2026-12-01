import os
import tempfile
import time
import unittest
from pathlib import Path

import numpy as np

import store
from ui_helpers import (
    add_chat_message,
    answer_markdown,
    create_chat,
    indexing_status,
    indexing_status_tone,
    migrate_legacy_chats,
    repository_chat_state,
    repository_statistics,
    source_reference,
    source_needs_refresh,
    suggested_questions,
)


class RepositoryUiHelperTests(unittest.TestCase):
    def test_statistics_separate_code_chunks_from_other_index_content(self):
        stats = repository_statistics([
            {"path": "src/App.java", "language": "java", "kind": "class"},
            {"path": "src/App.java", "language": "java", "kind": "function"},
            {"path": "legacy/main.py", "kind": "function"},
            {"path": "README.md", "language": "markdown", "kind": "heading"},
            {"path": "commit abc", "language": "text", "kind": "commit"},
        ])
        self.assertEqual(stats, {
            "files": 3, "chunks": 3, "languages": ["Java", "Python"]})

    def test_suggested_questions_use_repository_content(self):
        questions = suggested_questions([
            {"path": "auth.py", "symbol": "login",
             "text": "validate user authentication"},
            {"path": "models.py", "symbol": "Database",
             "text": "sqlite3.connect(path)"},
        ])
        self.assertIn("Where is authentication implemented?", questions)
        self.assertIn("Which modules handle database operations?", questions)
        self.assertNotIn("commit abc authentication", questions)
        irrelevant = suggested_questions([
            {"path": "README.md", "language": "markdown",
             "text": "Authentication and database setup"},
            {"path": "tests/test_login.py", "text": "sqlite3 and login_required"},
        ])
        self.assertNotIn("Where is authentication implemented?", irrelevant)
        self.assertNotIn("Which modules handle database operations?", irrelevant)

    def test_answer_export_preserves_claim_types_citations_and_missing_info(self):
        markdown = answer_markdown("Where is login handled?", {
            "claims": [
                {"text": "Login is handled in auth.py.", "verified": True,
                 "citations": [{"label": "auth.py:4-6",
                                "link": "https://example.test/auth.py#L4-L6"}]},
                {"text": "This likely protects private routes.", "verified": False,
                 "citations": []},
            ],
            "sources": [{"path": "auth.py", "start": 4, "end": 6,
                         "link": "https://example.test/auth.py#L4-L6"}],
            "missing": "The caller was not identified.",
        })
        self.assertIn("## Original question\nWhere is login handled?", markdown)
        self.assertIn("## Verified claims\n- Login is handled in auth.py.", markdown)
        self.assertIn("## Assumptions or inferences\n"
                      "- This likely protects private routes.", markdown)
        self.assertIn("[auth.py:4-6](https://example.test/auth.py#L4-L6)", markdown)
        self.assertIn("The caller was not identified.", markdown)

    def test_indexing_status_covers_all_repository_states(self):
        self.assertEqual(indexing_status(False), "Not indexed")
        self.assertEqual(indexing_status(True, "indexing"), "Indexing in progress")
        self.assertEqual(indexing_status(True), "Successfully indexed")
        self.assertEqual(indexing_status(True, refresh_required=True),
                         "Refresh required")
        self.assertEqual(indexing_status(True, "failed"), "Indexing failed")

    def test_indexing_status_tones_cover_visual_states(self):
        self.assertEqual(indexing_status_tone("Successfully indexed"), "success")
        self.assertEqual(indexing_status_tone("Refresh required"), "warning")
        self.assertEqual(indexing_status_tone("Indexing in progress"), "info")
        self.assertEqual(indexing_status_tone("Indexing failed"), "error")
        self.assertEqual(indexing_status_tone("unknown"), "muted")

    def test_source_reference_hides_url_and_exposes_it_on_hover(self):
        url = "https://github.com/example/project/blob/main/src/app.py#L3-L5"
        reference = source_reference("src/app.py:3-5", url, 2)
        self.assertIn(f'href="{url}"', reference)
        self.assertIn(f'title="{url}"', reference)
        self.assertTrue(reference.endswith(">Source 2</a>"))
        self.assertNotIn("src/app.py:3-5", reference)

        local = source_reference("src/app.py:3-5", "", 1)
        self.assertIn('title="src/app.py:3-5"', local)
        self.assertIn("Local source 1", local)

        unsafe = source_reference("src/app.py:3-5", "javascript:alert(1)", 1)
        self.assertNotIn("href=", unsafe)

    def test_chat_keeps_multiple_questions_and_uses_first_question_as_title(self):
        chat = create_chat()
        add_chat_message(chat, "  Explain   the architecture?  ", {"answer": 1})
        add_chat_message(chat, "Where does it start?", {"answer": 2})

        self.assertEqual(chat["title"], "Explain the architecture?")
        self.assertEqual(len(chat["messages"]), 2)
        self.assertEqual(chat["messages"][1][0], "Where does it start?")

    def test_migrated_chat_preserves_messages_and_chat_ids_are_unique(self):
        messages = [("First?", {"answer": 1}), ("Second?", {"answer": 2})]
        migrated = create_chat(messages)
        new_chat = create_chat()

        self.assertEqual(migrated["messages"], messages)
        self.assertNotEqual(migrated["id"], new_chat["id"])
        self.assertEqual(new_chat["title"], "New chat")

    def test_legacy_question_history_migrates_into_a_single_chat(self):
        sessions = {}
        active_ids = {}
        messages = [("First?", {}), ("Follow-up?", {})]
        migrate_legacy_chats(
            sessions, active_ids,
            {"repo-a": messages}, {"repo-a": [messages[0]]})

        self.assertEqual(sessions["repo-a"][0]["messages"], messages)
        self.assertEqual(sessions["repo-a"][0]["title"], "First?")
        self.assertEqual(active_ids["repo-a"], sessions["repo-a"][0]["id"])

    def test_chat_sessions_are_isolated_by_repository(self):
        sessions = {}
        active_ids = {}
        first_chats, _ = repository_chat_state(sessions, active_ids, "repo-a")
        first_chat = create_chat()
        add_chat_message(first_chat, "Question in A?", {"answer": "A"})
        first_chats.append(first_chat)
        active_ids["repo-a"] = first_chat["id"]

        second_chats, _ = repository_chat_state(sessions, active_ids, "repo-b")
        second_chat = create_chat()
        add_chat_message(second_chat, "Question in B?", {"answer": "B"})
        second_chats.append(second_chat)
        active_ids["repo-b"] = second_chat["id"]

        _, active_a = repository_chat_state(sessions, active_ids, "repo-a")
        _, active_b = repository_chat_state(sessions, active_ids, "repo-b")
        self.assertEqual(active_a["messages"][0][0], "Question in A?")
        self.assertEqual(active_b["messages"][0][0], "Question in B?")

    def test_local_refresh_detects_newer_files_and_deletions(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "project"
            source.mkdir()
            source_file = source / "app.py"
            source_file.write_text("print('hello')\n", encoding="utf-8")
            meta_file = root / "meta.json"
            meta_file.write_text("{}", encoding="utf-8")

            old_time = time.time() - 120
            os.utime(source_file, (old_time, old_time))
            os.utime(meta_file, (old_time + 60, old_time + 60))
            meta = {"source_type": "local", "local_path": str(source)}
            chunks = [{"path": "app.py", "kind": "function"}]
            self.assertFalse(source_needs_refresh(
                "local__test", meta, meta_file, chunks))

            os.utime(source_file, (old_time + 120, old_time + 120))
            self.assertTrue(source_needs_refresh(
                "local__test", meta, meta_file, chunks))

            source_file.unlink()
            self.assertTrue(source_needs_refresh(
                "local__test", meta, meta_file, chunks))

    def test_read_chunks_does_not_require_embedding_file(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            chunk = {"path": "main.py", "kind": "function", "text": "pass"}
            store.save_index(folder, [chunk], np.ones((1, 2)), {})
            meta = store.read_meta(folder)
            (folder / meta["vectors_file"]).unlink()
            self.assertEqual(store.read_chunks(folder), [chunk])


if __name__ == "__main__":
    unittest.main()
