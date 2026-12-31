"""Use a real temporary workspace, including native SQLCipher when installed."""
from contextlib import closing
import os
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from contract_intelligence.live_store import open_encrypted
from contract_intelligence.workspace_admin import authenticate, grant, revoke
from contract_intelligence.workspace_store import ConflictError, Store

try:
    import sqlcipher3  # noqa: F401
except (ImportError, OSError):
    AVAILABLE = False
else:
    AVAILABLE = True

PASSWORD = "Fictional café's sample passphrase"


@unittest.skipUnless(os.name == "posix", "POSIX workspace required")
class LiveStoreTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve() / "sample #1"

    def test_no_plaintext_fallback(self):
        with patch.dict(sys.modules, {"sqlcipher3": None}), self.assertRaises(ImportError):
            open_encrypted(self.root, PASSWORD)
        with patch.dict(sys.modules, {"sqlcipher3": sqlite3}), self.assertRaisesRegex(ValueError, "SQLCipher"):
            open_encrypted(self.root, PASSWORD)
        self.assertFalse(self.root.exists())

    def test_password_rules(self):
        for invalid in ("", "short", " " * 30, "a" * 1025, PASSWORD + "\x00", "x'" + "1" * 64 + "'"):
            with self.assertRaises(ValueError):
                open_encrypted(self.root, invalid)
        self.assertFalse(self.root.exists())

    def test_plaintext_mode_rejects_encrypted_path(self):
        self.root.mkdir(mode=0o700)
        (self.root / "workspace.sqlcipher").touch(mode=0o600)
        with self.assertRaises(ValueError):
            Store(self.root)
        self.assertFalse((self.root / "workspace.sqlite3").exists())

    @unittest.skipUnless(AVAILABLE, "Optional SQLCipher driver required")
    def test_reopen_and_reject_wrong_key(self):
        store = open_encrypted(self.root, PASSWORD)
        record = store.create("Synthetic title", {"test": "Synthetic private text"}, "A")
        current = store.append(record["id"], 1, {"x": 100}, "B")
        self.assertEqual(store.path.stat().st_mode & 0o777, 0o600)
        original = store.path.read_bytes()
        self.assertFalse(original.startswith(b"SQLite format 3"))
        for marker in (record["title"], record["data"]["test"], PASSWORD):
            self.assertNotIn(marker.encode(), original)
        with self.assertRaises(ValueError):
            Store(self.root)
        with closing(sqlite3.connect(store.path.as_uri() + "?mode=ro", uri=True)) as plain:
            with self.assertRaises(sqlite3.DatabaseError):
                plain.execute("SELECT * FROM revisions").fetchall()
        with self.assertRaises(ValueError) as rejected:
            open_encrypted(self.root, PASSWORD + " error")
        self.assertNotIn(PASSWORD, str(rejected.exception))
        self.assertEqual(store.path.read_bytes(), original)
        self.assertFalse((self.root / "workspace.sqlite3").exists())
        reopened = open_encrypted(self.root, PASSWORD)
        self.assertEqual(reopened.get(record["id"], 1), record)
        self.assertEqual(reopened.get(record["id"]), current)
        with self.assertRaises(ConflictError):
            reopened.append(record["id"], 1, {}, "C")

    @unittest.skipUnless(AVAILABLE, "Optional SQLCipher driver required")
    def test_plaintext_is_not_converted(self):
        store = Store(self.root)
        original = store.path.read_bytes()
        with self.assertRaises(ValueError):
            open_encrypted(self.root, PASSWORD)
        self.assertFalse((self.root / "workspace.sqlcipher").exists())
        self.assertEqual(store.path.read_bytes(), original)

    @unittest.skipUnless(AVAILABLE, "Optional SQLCipher driver required")
    def test_role_persistence(self):
        store = open_encrypted(self.root, PASSWORD)
        token = grant(store, "sample", "editor")
        reopened = open_encrypted(self.root, PASSWORD)
        self.assertEqual(authenticate(reopened, token), ("sample", "editor"))
        revoke(reopened, "sample")
        self.assertIsNone(authenticate(store, token))

    @unittest.skipUnless(AVAILABLE, "Optional SQLCipher driver required")
    def test_bad_sidecar(self):
        store = open_encrypted(self.root, PASSWORD)
        (self.root / "workspace.sqlcipher-journal").symlink_to(store.path)
        with self.assertRaises(ValueError):
            store.list_matters()

    @unittest.skipUnless(AVAILABLE, "Optional SQLCipher driver required")
    def test_vault_to_fresh_encrypted_root(self):
        try:
            import cryptography  # noqa: F401
        except ImportError:
            self.skipTest("Optional cryptography package required")
        from contract_intelligence.workspace_vault import seal, unseal
        source = open_encrypted(self.root, PASSWORD)
        record = source.create("Synthetic record", {"note": "Fictional text"}, "A")
        token = grant(source, "sample", "editor")
        archive = self.root.parent / "sealed"
        target = self.root.parent / "fresh"
        backup_key = "Separate snapshot passphrase"
        next_key = "New synthetic live passphrase"
        result = seal(source, archive, backup_key)
        with self.assertRaises(ValueError):
            Store(archive)
        with self.assertRaises(ValueError):
            open_encrypted(archive, PASSWORD)
        with self.assertRaises(ValueError):
            unseal(archive, target, PASSWORD, live_password=next_key)
        self.assertFalse(target.exists())
        with self.assertRaises(ValueError):
            unseal(archive, self.root, backup_key, live_password=next_key)
        self.assertEqual(result, unseal(archive, target, backup_key, live_password=next_key))
        self.assertFalse((target / "workspace.sqlite3").exists())
        restored = open_encrypted(target, next_key)
        self.assertEqual(restored.get(record["id"]), record)
        self.assertIsNone(authenticate(restored, token))
        self.assertEqual(authenticate(source, token), ("sample", "editor"))
        self.assertNotIn(b"Fictional text", restored.path.read_bytes())
