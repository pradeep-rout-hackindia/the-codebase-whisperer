import contextlib
import io
import json
import os
import subprocess
import unittest
from unittest import mock

import repository
import search
import sync

from .helpers import FakeClient, commit, temporary_folder


class RepositoryValidationTests(unittest.TestCase):
    def test_local_access_is_disabled_without_explicit_opt_in(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertFalse(repository.local_folders_enabled())

    def test_local_access_is_enabled_by_explicit_local_opt_in(self):
        with mock.patch.dict(os.environ, {
                "CODEBASE_WHISPERER_DISABLE_LOCAL_FOLDERS": "0"}):
            self.assertTrue(repository.local_folders_enabled())

    def test_ui_toggle_requires_explicit_trusted_run_opt_in(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertFalse(repository.local_folder_toggle_allowed())
            self.assertFalse(repository.local_folders_enabled(ui_enabled=True))

        with mock.patch.dict(os.environ, {
                "CODEBASE_WHISPERER_ALLOW_LOCAL_FOLDER_TOGGLE": "1",
                "CODEBASE_WHISPERER_DISABLE_LOCAL_FOLDERS": "1"}):
            self.assertTrue(repository.local_folder_toggle_allowed())
            self.assertFalse(repository.local_folders_enabled())
            self.assertTrue(repository.local_folders_enabled(ui_enabled=True))
            self.assertFalse(repository.local_folders_enabled(ui_enabled=False))

    def test_rejects_missing_and_non_directory_local_paths(self):
        with temporary_folder() as folder:
            file = folder / "project.txt"
            file.write_text("not a directory", encoding="utf-8")
            for path in (folder / "missing", file):
                with self.subTest(path=path):
                    with self.assertRaisesRegex(ValueError, "does not exist"):
                        repository.validate_local_folder(str(path))

    def test_rejects_unsafe_or_malformed_github_urls(self):
        invalid = (
            "http://github.com/owner/repository",
            "https://not-github.com/owner/repository",
            "https://user:token@github.com/owner/repository",
            "https://github.com/owner/repository/tree/main",
            "https://github.com/owner/repository?token=secret",
            "https://github.com/../repository",
        )
        for url in invalid:
            with self.subTest(url=url):
                with self.assertRaises(ValueError):
                    repository.validate_github_url(url)

    def test_normalizes_github_urls(self):
        self.assertEqual(
            repository.validate_github_url(" https://github.com/owner/repository.git/ "),
            "https://github.com/owner/repository")


class RepositoryConnectionTests(unittest.TestCase):
    def test_successful_github_connection_checks_git_access_without_shell(self):
        url = "https://github.com/owner/repository"
        with mock.patch("repository.subprocess.run") as run, \
                mock.patch("ingest.build_index") as build:
            run.return_value.stdout = "0123456789\tHEAD\n"
            self.assertEqual(repository.connect_github_repository(url), "owner__repository")
        run.assert_called_once_with(
            ["git", "ls-remote", url, "HEAD"], check=True, capture_output=True,
            text=True, timeout=30)
        build.assert_called_once_with(url, client=None)

    def test_empty_github_repository_is_not_reported_as_connected(self):
        with mock.patch("repository.subprocess.run") as run, \
                mock.patch("ingest.build_index") as build:
            run.return_value.stdout = ""
            with self.assertRaisesRegex(ValueError, "empty or has no default branch"):
                repository.connect_github_repository("https://github.com/owner/empty")
        build.assert_not_called()

    def test_invalid_github_url_never_runs_git(self):
        with mock.patch("repository.subprocess.run") as run:
            with self.assertRaises(ValueError):
                repository.connect_github_repository("https://example.com/owner/repository")
        run.assert_not_called()

    def test_inaccessible_github_repository_reports_safe_error(self):
        error = subprocess.CalledProcessError(128, ["git"], stderr="authentication failed")
        with mock.patch("repository.subprocess.run", side_effect=error), \
                mock.patch("ingest.build_index") as build:
            with self.assertRaisesRegex(ValueError, "could not access") as raised:
                repository.connect_github_repository("https://github.com/owner/private")
        self.assertNotIn("authentication failed", str(raised.exception))
        build.assert_not_called()

    def test_local_access_can_be_disabled(self):
        with mock.patch.dict(os.environ, {"CODEBASE_WHISPERER_DISABLE_LOCAL_FOLDERS": "1"}):
            with self.assertRaisesRegex(ValueError, "disabled"):
                repository.connect_local_repository("C:\\private\\project")

    def test_trusted_ui_toggle_can_connect_a_local_repository(self):
        with temporary_folder() as folder, mock.patch.dict(os.environ, {
                "CODEBASE_WHISPERER_ALLOW_LOCAL_FOLDER_TOGGLE": "1",
                "CODEBASE_WHISPERER_DISABLE_LOCAL_FOLDERS": "1"}):
            with mock.patch(
                    "ingest.build_local_index", return_value="local__test") as build:
                connected = repository.connect_local_repository(
                    str(folder), ui_enabled=True)

        self.assertEqual(connected, "local__test")
        build.assert_called_once_with(folder.resolve(), client=None)

    def test_local_connection_indexes_and_switches_without_mixing(self):
        with temporary_folder() as folder, mock.patch.dict(
                os.environ, {"CODEBASE_WHISPERER_DISABLE_LOCAL_FOLDERS": "0"}):
            alpha = folder / "alpha"
            beta = folder / "beta"
            commit(alpha, {"main.py": "def alpha_feature():\n    return 'alpha'\n",
                           ".env": "API_KEY=never-index\n"})
            commit(beta, {"main.py": "def beta_feature():\n    return 'beta'\n"})

            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                first = repository.connect_local_repository(str(alpha), client=FakeClient())
                second = repository.connect_local_repository(str(beta), client=FakeClient())

            self.assertNotEqual(first, second)
            self.assertNotIn(str(alpha), output.getvalue())
            first_chunks, _, first_meta = search.load_index(first)
            self.assertEqual(first_meta["source_type"], "local")
            self.assertNotIn("never-index", "\n".join(c["text"] for c in first_chunks))
            self.assertEqual(search.search(first, "alpha_feature", mode="keyword")[0]["path"],
                             "main.py")
            second_results = search.search(second, "alpha_feature", mode="keyword")
            self.assertTrue(second_results)
            self.assertTrue(all("alpha_feature" not in c["text"] for c in second_results))
            result = search.search(first, "alpha_feature", mode="keyword")[0]
            self.assertEqual(result["link"], "")

    def test_local_sync_uses_saved_source_without_logging_path(self):
        with temporary_folder() as folder, mock.patch.dict(
                os.environ, {"CODEBASE_WHISPERER_DISABLE_LOCAL_FOLDERS": "0"}):
            source = folder / "secret-project-name"
            source.mkdir()
            index = folder / "data" / "local__abc"
            index.mkdir(parents=True)
            (index / "meta.json").write_text(json.dumps({
                "source_type": "local", "local_path": str(source)
            }), encoding="utf-8")
            output = io.StringIO()
            with mock.patch("sync.build_local_index") as build, \
                    contextlib.redirect_stdout(output):
                # The sync report must identify the source type, not print its absolute path.
                sync.sync_once()
            build.assert_called_once_with(str(source), client=None)
            self.assertNotIn(str(source), output.getvalue())

    def test_local_sync_refreshes_index_after_source_changes(self):
        with temporary_folder() as folder, mock.patch.dict(
                os.environ, {"CODEBASE_WHISPERER_DISABLE_LOCAL_FOLDERS": "0"}):
            source = folder / "project"
            commit(source, {"main.py": "def before_refresh():\n    return 1\n"})
            repo = repository.connect_local_repository(str(source), client=FakeClient())
            (source / "main.py").write_text(
                "def after_refresh():\n    return 2\n", encoding="utf-8")

            sync.sync_once(client=FakeClient())

            chunks, _, _ = search.load_index(repo)
            source_text = "\n".join(chunk["text"] for chunk in chunks)
            self.assertIn("after_refresh", source_text)
            self.assertNotIn("before_refresh", source_text)

    def test_local_sync_respects_disabled_access(self):
        with temporary_folder() as folder, mock.patch.dict(
                os.environ, {"CODEBASE_WHISPERER_DISABLE_LOCAL_FOLDERS": "1"}):
            source = folder / "not-accessible"
            index = folder / "data" / "local__disabled"
            index.mkdir(parents=True)
            (index / "meta.json").write_text(json.dumps({
                "source_type": "local", "local_path": str(source)
            }), encoding="utf-8")
            output = io.StringIO()
            with mock.patch("sync.build_local_index") as build, \
                    contextlib.redirect_stdout(output):
                sync.sync_once()
            build.assert_not_called()
            self.assertIn("unavailable", output.getvalue())

    def test_github_sync_reindexes_and_records_new_revision(self):
        with temporary_folder() as folder:
            index = folder / "data" / "owner__demo"
            index.mkdir(parents=True)
            meta_file = index / "meta.json"
            meta_file.write_text(json.dumps({
                "source_type": "github",
                "url": "https://github.com/owner/demo",
                "commit": "old",
            }), encoding="utf-8")

            def reindex(url, client=None):
                self.assertEqual(url, "https://github.com/owner/demo")
                meta = json.loads(meta_file.read_text(encoding="utf-8"))
                meta["commit"] = "new"
                meta_file.write_text(json.dumps(meta), encoding="utf-8")

            with mock.patch("sync.build_index", side_effect=reindex), \
                    mock.patch("sync.summarise", return_value="Summary"):
                sync.sync_once(client=FakeClient())

            self.assertTrue((index / "changes.md").exists())
            self.assertIn("Compare old to new", (index / "changes.md").read_text(
                encoding="utf-8"))

    def test_local_non_git_folder_indexes_source_and_skips_generated_folders(self):
        with temporary_folder() as folder, mock.patch.dict(
                os.environ, {"CODEBASE_WHISPERER_DISABLE_LOCAL_FOLDERS": "0"}):
            source = folder / "plain-project"
            (source / "src").mkdir(parents=True)
            (source / "node_modules" / "package").mkdir(parents=True)
            (source / ".venv" / "Lib").mkdir(parents=True)
            (source / "src" / "main.py").write_text(
                "def useful_function():\n    return 'source'\n", encoding="utf-8")
            (source / "node_modules" / "package" / "copy.py").write_text(
                "vendor code\n", encoding="utf-8")
            (source / ".venv" / "Lib" / "copy.py").write_text(
                "environment code\n", encoding="utf-8")

            repo = repository.connect_local_repository(str(source), client=FakeClient())
            chunks, _, _ = search.load_index(repo)

            self.assertEqual({chunk["path"] for chunk in chunks}, {"src/main.py"})


if __name__ == "__main__":
    unittest.main()
