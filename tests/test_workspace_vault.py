"""Fictional vault fixtures. No client documents or external services."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from contract_intelligence import workspace_vault as vault
from contract_intelligence.workspace_admin import authenticate, grant
from contract_intelligence.workspace_store import Store

try:
    import cryptography  # noqa: F401
except ImportError:
    HAS_CRYPTO = False
else:
    HAS_CRYPTO = True


@unittest.skipUnless(os.name == "posix" and HAS_CRYPTO, "POSIX and optional cryptography required")
class VaultTests(unittest.TestCase):
    password = "Synthetic test phrase only"

    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.parent = Path(directory.name).resolve()
        self.root = self.parent / "workspace"
        self.target = self.parent / "vault"
        self.restored = self.parent / "restored"
        self.store = Store(self.root)
        self.record = self.store.create("Synthetic record marker", {"test": "Café\nEnd"}, "Sample")
        self.store.append(self.record["id"], 1, {}, "Review")

    def test_roundtrip_no_plaintext_or_grants(self):
        token = grant(self.store, "sample", "viewer")
        summary = vault.seal(self.root, self.target, self.password)
        self.assertEqual(summary["revisions"], 2)
        snapshot = self.target / "workspace.vault"
        self.assertEqual(list(self.target.iterdir()), [snapshot])
        self.assertEqual(snapshot.stat().st_mode & 0o777, 0o600)
        blob = snapshot.read_bytes()
        for secret in (self.record["title"], self.password, token):
            self.assertNotIn(secret.encode(), blob)
            self.assertNotIn(secret, str(summary))
        other = vault.seal(self.root, self.parent / "another", self.password)
        self.assertNotEqual(summary["sha256"], other["sha256"])
        self.assertEqual(vault.unseal(self.target, self.restored, self.password), summary)
        restored = Store(self.restored)
        self.assertEqual(restored.get(self.record["id"], 1), self.record)
        self.assertEqual(restored.history(self.record["id"]), self.store.history(self.record["id"]))
        self.assertIsNone(authenticate(restored, token))
        with self.assertRaises(ValueError):
            vault.unseal(self.target, self.root, self.password)

    def test_wrong_password_and_tampering_leave_no_destination(self):
        vault.seal(self.root, self.target, self.password)
        with self.assertRaisesRegex(ValueError, "Cannot authenticate"):
            vault.unseal(self.target, self.restored, "Incorrect test passphrase")
        path = self.target / "workspace.vault"
        original = path.read_bytes()
        for index in (0, len(vault._MAGIC), vault._HEADER, -1):
            changed = bytearray(original)
            changed[index] ^= 1
            path.write_bytes(changed)
            with self.assertRaises(ValueError):
                vault.unseal(self.target, self.restored, self.password)
            self.assertFalse(self.restored.exists())

    def test_envelope_limits(self):
        with self.assertRaises(ValueError):
            vault.seal(self.root, self.target, "")
        with patch.object(vault, "_LIMIT", 128), self.assertRaises(ValueError):
            vault.seal(self.root, self.target, self.password)
        self.assertFalse(self.target.exists())
        self.target.mkdir(mode=0o700)
        path = self.target / "workspace.vault"
        path.write_bytes(b"x")
        path.chmod(0o600)
        with path.open("ab") as stream:
            stream.truncate(vault._HEADER + vault._LIMIT + vault._TAG + 1)
        with self.assertRaisesRegex(ValueError, "too large"):
            vault.unseal(self.target, self.restored, self.password)
        self.assertFalse(self.restored.exists())
