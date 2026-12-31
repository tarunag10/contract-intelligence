import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from contract_intelligence import workspace_admin as admin
from contract_intelligence.workspace_store import Store


@unittest.skipUnless(os.name == "posix", "Requires POSIX permissions")
class WorkspaceAdminTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name).resolve()
        self.root = self.path / "app"
        self.backup = self.path / "snapshot"
        self.restored = self.path / "restored"

    def test_grants_persist_rotate_and_revoke(self):
        store = Store(self.root)
        token = admin.grant(store, "alice", "viewer")
        self.assertNotIn(token.encode(), store.path.read_bytes())
        self.assertEqual(admin.authenticate(Store(self.root), token), ("alice", "viewer"))
        self.assertIsNone(admin.authenticate(Store(self.restored), token))
        second = admin.grant(store, "alice", "reviewer")
        self.assertIsNone(admin.authenticate(store, token))
        self.assertEqual(admin.authenticate(store, second), ("alice", "reviewer"))
        admin.revoke(store, "alice")
        self.assertIsNone(admin.authenticate(Store(self.root), second))
        for user, role in [("a", "super"), ("System", "editor"), ("", "admin"), ("../test", "editor")]:
            with self.assertRaises(ValueError):
                admin.grant(store, user, role)

    def test_verified_snapshot_excludes_capabilities(self):
        store = Store(self.root)
        token = admin.grant(store, "alice", "editor")
        record = store.create("Example", {"x": "á"}, "A")
        store.append(record["id"], 1, {"x": "b"}, "B")
        summary = admin.backup(self.root, self.backup)
        self.assertEqual(summary["revisions"], 2)
        with self.assertRaises(ValueError):
            Store(self.backup)
        self.assertEqual(admin.restore(self.backup, self.restored), summary)
        restored = Store(self.restored)
        self.assertEqual(restored.history(record["id"]), store.history(record["id"]))
        self.assertEqual(restored.get(record["id"], 1), record)
        self.assertIsNone(admin.authenticate(restored, token))
        self.assertEqual(admin.authenticate(store, token), ("alice", "editor"))
        with self.assertRaises(ValueError):
            admin.restore(self.backup, self.root)
        with self.assertRaises(ValueError):
            admin.backup(self.root, self.backup)

    def test_reject_corruption_and_symlinks(self):
        Store(self.root)
        admin.backup(self.root, self.backup)
        link = self.path / "alias"
        link.symlink_to(self.backup)
        with self.assertRaises(ValueError):
            admin.restore(link, self.restored)
        with (self.backup / "snapshot.sqlite3").open("ab") as stream:
            stream.write(b"damage")
        with self.assertRaises(ValueError):
            admin.restore(self.backup, self.restored)
        self.assertFalse(self.restored.exists())

    def test_migration_preserves_old_and_new(self):
        legacy = Store(self.root, _create_version=1)
        record = legacy.create("First", {}, "A")
        with self.assertRaises(ValueError):
            admin.grant(legacy, "alice", "editor")
        result = admin.migrate(self.root, self.backup)
        self.assertEqual(result["schema"], 2)
        self.assertEqual(Store(self.root).get(record["id"]), record)
        admin.grant(legacy, "alice", "editor")
        self.assertEqual(admin.restore(self.backup, self.restored)["schema"], 1)
        self.assertEqual(Store(self.restored).get(record["id"]), record)

    def test_migration_rolls_back_after_schema_change(self):
        legacy = Store(self.root, _create_version=1)
        record = legacy.create("Initial", {}, "A")
        audit = admin._audit

        def reject_new_schema(db):
            if admin._schema_version(db) == 2:
                raise ValueError("Simulated verification failure")
            return audit(db)

        with patch.object(admin, "_audit", side_effect=reject_new_schema), self.assertRaisesRegex(ValueError, "Simulated"):
            admin.migrate(self.root, self.backup)
        with Store(self.root)._db() as db:
            self.assertEqual(admin._schema_version(db), 1)
        self.assertEqual(legacy.get(record["id"]), record)
        self.assertEqual(admin.restore(self.backup, self.restored)["schema"], 1)
