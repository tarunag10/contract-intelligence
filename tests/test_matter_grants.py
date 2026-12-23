import hashlib
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from contract_intelligence.workspace_admin import ROLES, authenticate, authenticated_scope, grant, revoke
from contract_intelligence.workspace_store import Store


@unittest.skipUnless(os.name == "posix", "POSIX workspace required")
class MatterGrants(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.store = Store(self.root / "one")
        self.first = self.store.create("Sample A", {}, "Owner")["id"]
        self.second = self.store.create("Sample B", {}, "Owner")["id"]

    def test_scope_is_bound_to_complete_token(self):
        token = grant(self.store, "Alice", "viewer", matter_id=self.first)
        restarted = Store(self.store.root)
        self.assertEqual(authenticate(restarted, token), ("Alice", "viewer"))
        self.assertEqual(authenticated_scope(token), self.first)
        with restarted._db() as db:
            digest = db.execute("SELECT token_hash FROM members WHERE username='Alice'").fetchone()[0]
        self.assertEqual(digest, hashlib.sha256(token.encode()).hexdigest())
        bare = token.split(".")[1]
        for other in (bare, self.second + "." + bare, token + ".", token + "\n", "." + token):
            self.assertIsNone(authenticate(self.store, other))
        self.assertIsNone(authenticate(Store(self.root / "two"), token))

    def test_regrant_changes_scope_and_revokes_previous_tokens(self):
        previous = grant(self.store, "Bob", "viewer")
        self.assertIsNone(authenticated_scope(previous))
        self.assertIsNone(authenticate(self.store, self.first + "." + previous))
        for role in ROLES:
            for key in (self.first, self.second, None):
                token = grant(self.store, "Bob", role, matter_id=key)
                self.assertIsNone(authenticate(self.store, previous))
                self.assertEqual(authenticate(self.store, token), ("Bob", role))
                self.assertEqual(authenticated_scope(token), key)
                previous = token
        scoped = grant(self.store, "Bob", "reviewer", matter_id=self.first)
        revoke(self.store, "Bob")
        self.assertIsNone(authenticate(self.store, scoped))

    def test_bad_target_fails_without_rotating(self):
        old = grant(self.store, "User", "editor", matter_id=self.second)
        for bad in ("", "0" * 32, "A" * 32, self.first + ".", " ", 1, []):
            with self.assertRaises(ValueError):
                grant(self.store, "User", "editor", matter_id=bad)
        self.assertEqual(authenticate(self.store, old), ("User", "editor"))
        with self.assertRaises(ValueError):
            authenticated_scope("unknown")

    def test_missing_head_invalidates_scope(self):
        token = grant(self.store, "User", "admin", matter_id=self.first)
        with self.store._db(write=True) as db:
            db.execute("DELETE FROM heads WHERE id=?", (self.first,))
        self.assertIsNone(authenticate(self.store, token))
