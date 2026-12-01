import json
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

import history
import ingest
import search
import store

from .helpers import FakeClient, commit, quietly, temporary_folder
from search import called_java_types

TOKEN = "github_" + "pat_" + "Z9y8" * 8


def chunk(n):
    return {"path": f"{n}.txt", "start": 1, "end": 1, "kind": "text", "symbol": "",
            "text": str(n), "hash": str(n)}


class StoreTests(unittest.TestCase):
    def test_reads_index_from_earlier_version(self):
        with temporary_folder() as folder:
            (folder / "chunks.jsonl").write_text(json.dumps(chunk(1)) + "\n")
            np.save(folder / "vectors.npy", np.ones((1, 3)))
            (folder / "meta.json").write_text('{"url": "u", "commit": "c"}')
            self.assertEqual(len(store.read_index(folder)[0]), 1)

    def test_interrupted_save_keeps_previous_index(self):
        for broken in ("np.save", "os.replace"):
            with temporary_folder() as folder:
                store.save_index(folder, [chunk(1)], np.ones((1, 3)), {"commit": "old"})
                target = f"store.{broken}"
                with mock.patch(target, side_effect=OSError("disk full")):
                    with self.assertRaises(OSError):
                        store.save_index(folder, [chunk(1), chunk(2)], np.ones((2, 3)),
                                         {"commit": "new"})
                chunks, vectors, meta = store.read_index(folder)
                self.assertEqual((len(chunks), len(vectors), meta["commit"]), (1, 1, "old"))

    def test_old_versions_are_cleaned_up(self):
        with temporary_folder() as folder:
            for n in range(4):
                store.save_index(folder, [chunk(n)], np.ones((1, 3)), {})
            self.assertEqual(len(list(folder.glob("chunks*.jsonl"))), 2)


class IngestTests(unittest.TestCase):
    def test_full_cycle(self):
        with temporary_folder() as folder, \
                mock.patch.object(history, "issue_chunks", return_value=[]):
            source = folder / "owner" / "demo"
            commit(source, {"app.py": "def hello():\n    return 1\n",
                            "old.txt": "remove me\n",
                            "config.yml": f"api_token: {TOKEN}\n",
                            ".env": "KEY=never-index\n"}, f"add token {TOKEN}")
            url, client = source.as_posix(), FakeClient()
            quietly(ingest.build_index, url, client=client)
            sent = "\n".join(client.sent)
            self.assertNotIn(TOKEN, sent)  # neither from the file nor the commit message
            self.assertNotIn("never-index", sent)
            saved = "".join(p.read_text() for p in Path("data").rglob("chunks*.jsonl"))
            self.assertNotIn(TOKEN, saved)

            again = FakeClient()
            quietly(ingest.build_index, url, client=again)
            self.assertEqual(again.sent, [])  # nothing changed, nothing embedded

            commit(source, {"old.txt": None, "new.txt": "fresh\n"})
            with self.assertRaises(ConnectionError):
                quietly(ingest.build_index, url, client=FakeClient(fail=True))
            paths = {c["path"] for c in search.load_index("owner__demo")[0]}
            self.assertIn("old.txt", paths)  # last good index survived the failure

            quietly(ingest.build_index, url, client=FakeClient())
            paths = {c["path"] for c in search.load_index("owner__demo")[0]}
            self.assertIn("new.txt", paths)
            self.assertNotIn("old.txt", paths)

            found = search.search("owner__demo", "hello", k=3, mode="keyword")
            self.assertEqual(found[0]["path"], "app.py")


class JavaRelationshipTests(unittest.TestCase):

    def test_java_relationship_expansion(self):
        chunks = [
            {
                "path": "OwnerController.java",
                "language": "java",
                "kind": "class",
                "symbol": "OwnerController",
                "start": 1,
                "text": "class OwnerController { private OwnerService service; }"
            },
            {
                "path": "OwnerService.java",
                "language": "java",
                "kind": "class",
                "symbol": "OwnerService",
                "start": 1,
                "text": "class OwnerService { private OwnerRepository repository; }"
            },
            {
                "path": "OwnerService.java",
                "language": "java",
                "kind": "function",
                "symbol": "OwnerService.findOwner",
                "start": 5,
                "text": "return repository.findById(id);"
            },
            {
                "path": "OwnerRepository.java",
                "language": "java",
                "kind": "class",
                "symbol": "OwnerRepository",
                "start": 1,
                "text": "interface OwnerRepository {}"
            }
        ]

        related = search.called_java_types(chunks, [0], 6)

        self.assertIn(1, related)
        self.assertIn(2, related)
        self.assertIn(3, related)