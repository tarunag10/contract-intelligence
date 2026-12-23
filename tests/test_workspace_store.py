import os
import sqlite3
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from contract_intelligence.workspace_store import Store, ConflictError


@unittest.skipUnless(os.name == "posix", "Local POSIX permissions required")
class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.parent = Path(tmp.name).resolve()
        self.root = self.parent / "private"
        self.store = Store(self.root)
        self.path = self.root / "workspace.sqlite3"

    def test_restart_history_and_isolation(self):
        data = {"documents": ["A", "é"]}
        first = self.store.create("Example", data, "Alice")
        other = self.store.create("Other", {}, "Bob")
        data["documents"].append("B")
        second = self.store.append(first["id"], 1, data, "Bob")
        self.assertNotEqual(first["sha256"], second["sha256"])
        self.assertEqual(first["data"]["documents"], ["A", "é"])
        store = Store(self.root)
        self.assertEqual(store.get(first["id"]), second)
        self.assertEqual(store.get(first["id"], 1), first)
        self.assertEqual(store.get(other["id"]), other)
        summaries = store.history(first["id"])
        self.assertEqual([r["revision"] for r in summaries], [1, 2])
        self.assertNotIn("data", summaries[0])
        self.assertEqual(len(store.list_matters()), 2)
        self.assertIn(summaries[1], store.list_matters())
        with self.assertRaises(KeyError):
            store.get(first["id"], 3)
        with self.assertRaises(KeyError):
            store.history("f" * 32)

    def test_parallel_writers_and_rollback(self):
        key = self.store.create("First", {}, "A")["id"]
        wait = threading.Barrier(2)

        def worker(actor):
            store = Store(self.root)
            wait.wait(timeout=5)
            try:
                return store.append(key, 1, {"writer": actor}, actor)["revision"]
            except ConflictError:
                return "stale"

        with ThreadPoolExecutor(2) as pool:
            self.assertCountEqual(pool.map(worker, ["A", "B"]), [2, "stale"])
        with self.assertRaises(ConflictError):
            self.store.append(key, 1, {}, "lost")
        self.assertEqual(len(self.store.history(key)), 2)

    def test_bad_fields(self):
        for data in [[], {"bad": float("nan")}, {5: "key"}, {"bad": (1, 2)}]:
            with self.assertRaises(ValueError):
                self.store.create("Sample", data, "Bob")
        for title, actor in [(" ", "A"), ("Title", "\n")]:
            with self.assertRaises(ValueError):
                self.store.create(title, {}, actor)
        self.assertEqual(self.store.list_matters(), [])
        with self.assertRaises(ValueError):
            self.store.get("a" * 32, True)

    def test_private_permissions_and_link_refusal(self):
        self.assertEqual(self.root.stat().st_mode & 0o777, 0o700)
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)
        link = self.parent / "alias"
        link.symlink_to(self.root, target_is_directory=True)
        for root in [link, link / "nested", Path(__file__).resolve().parents[1] / "private-db"]:
            with self.assertRaises(ValueError):
                Store(root)
        journal = self.root / "workspace.sqlite3-journal"
        journal.symlink_to(self.path)
        with self.assertRaises(ValueError):
            self.store.list_matters()
        journal.unlink()
        self.path.chmod(0o644)
        with self.assertRaises(ValueError):
            Store(self.root)
        self.path.chmod(0o600)
        moved = self.parent / "moved"
        self.path.rename(moved)
        self.path.symlink_to(moved)
        with self.assertRaises(ValueError):
            self.store.list_matters()

    def test_schema_and_content_corruption(self):
        key = self.store.create("First", {}, "A")["id"]
        self.store.append(key, 1, {"foo": "bar"}, "B")
        db = sqlite3.connect(self.path)
        self.addCleanup(db.close)
        with db:
            db.execute("UPDATE revisions SET actor='changed' WHERE revision=1")
        with self.assertRaises(ValueError):
            self.store.get(key)
        with db:
            db.execute("PRAGMA user_version=42")
        with self.assertRaises(ValueError):
            Store(self.root)

    def test_bad_database_never_reinitialised(self):
        for bad in (b"", b"invalid database"):
            self.path.write_bytes(bad)
            with self.assertRaises(ValueError):
                Store(self.root)
            self.assertEqual(self.path.read_bytes(), bad)
