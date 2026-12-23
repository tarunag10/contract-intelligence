"""Exercise named access over real loopback HTTP and the shared admin parser."""
import argparse
from contextlib import closing, redirect_stderr, redirect_stdout
from http.client import HTTPConnection
from io import StringIO
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import unittest

from contract_intelligence import studio_cli
from contract_intelligence.workspace_admin import authenticate, grant, revoke
from contract_intelligence.workspace_app import BASE, Server
from contract_intelligence.workspace_store import Store

SESSION = "/api/v1/session"


@unittest.skipUnless(os.name == "posix", "Local POSIX workspace required")
class StudioAccessTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.parent = Path(temporary.name).resolve()
        self.root = self.parent / "workspace"
        self.server = Server(self.root)
        thread = Thread(target=self.server.serve_forever, args=(0.02,), daemon=True)
        thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(thread.join, 5)
        self.addCleanup(self.server.shutdown)
        self.parser = argparse.ArgumentParser()
        studio_cli.register(self.parser.add_subparsers(dest="command", required=True))

    def request(self, token, path, status=200, payload=None):
        headers = {"X-Workspace-Token": token}
        body = None
        if payload is not None:
            headers.update({"Origin": "http://" + self.server.host, "Content-Type": "application/json"})
            body = json.dumps(payload).encode()
        with closing(HTTPConnection("127.0.0.1", self.server.server_port, timeout=5)) as conn:
            conn.request("POST" if body else "GET", path, body=body, headers=headers)
            response = conn.getresponse()
            data = response.read()
            self.assertEqual(response.status, status, data[:150])
            self.assertNotIn(token.encode(), data)
            return json.loads(data) if response.getheader("Content-Type") == "application/json" else data

    def admin(self, *args, root=None):
        parsed = self.parser.parse_args(["admin", "--data-dir", str(root or self.root), *args])
        with redirect_stdout(StringIO()) as output:
            self.assertEqual(studio_cli.execute(parsed), 0)
        return json.loads(output.getvalue())

    # Lifecycle tests exercise the same loopback identity and revision policy.
    def test_lifecycle_scope_and_history(self):
        owner = self.server.token
        payload = self.request(owner, "/api/v1/lifecycle", 200, {"action": "example"})
        create = dict(title="Lifecycle", actor="Sample", request=payload, as_of=payload["as_of"])
        saved = self.request(owner, BASE + "/lifecycle", 201, create)
        self.request(owner, BASE + "/lifecycle", 201, dict(create, title="Hidden"))
        key = saved["id"]
        prefix = BASE + "/" + key
        viewer = grant(self.server.store, "watcher", "viewer", matter_id=key)
        editor = grant(self.server.store, "operator", "editor", matter_id=key)
        route = "/api/v1/portfolio"
        self.assertEqual(len(self.request(owner, route)), 2)
        self.assertEqual([r["title"] for r in self.request(viewer, route)], ["Lifecycle"])
        self.request(editor, BASE + "/lifecycle", 404, create)
        edit = dict(request=payload, revision=1, as_of="2027-07-20")
        self.request(viewer, prefix + "/lifecycle", 403, edit)
        revised = self.request(editor, prefix + "/lifecycle", 201, edit)
        self.assertEqual(revised["actor"], "operator")
        self.assertTrue(revised["data"]["report"]["obligations"]["blockers"])
        self.request(editor, prefix + "/lifecycle", 409, edit)
        self.assertEqual(self.request(viewer, prefix + "/revisions/1"), saved)
        self.request(owner, prefix + "/revisions/1/word", 422)
        self.request(editor, prefix + "/counter", 422, edit)
        normal = self.request(owner, BASE, 201, self.request(owner, "/api/v1/demo"))
        self.request(owner, BASE + "/" + normal["id"] + "/lifecycle", 422, dict(edit, actor="Editor"))

    def test_private_eval_cli_only(self):
        for action in ("blind", "import"):
            self.request(self.server.token, "/api/v1/counsel-eval", 403, {"action": action})

    def test_real_grants_and_revision_actors(self):
        tokens = {}
        for role in ("viewer", "editor", "reviewer", "admin"):
            user = "sample-" + role
            tokens[role] = grant(self.server.store, user, role)
            self.assertEqual(self.request(tokens[role], SESSION), {"user": user, "role": role, "encrypted": False})
        self.assertEqual(self.request(self.server.token, SESSION)["role"], "owner")
        editor, viewer, reviewer = tokens["editor"], tokens["viewer"], tokens["reviewer"]
        demo = self.request(editor, "/api/v1/demo")
        demo["actor"] = "Spoofed actor"
        for token in (viewer, reviewer):
            self.request(token, BASE, 403, demo)
        first = self.request(editor, BASE, 201, demo)
        self.assertEqual(first["actor"], "sample-editor")
        matter = BASE + "/" + first["id"]
        self.assertEqual(self.request(viewer, matter), first)
        for kind in ("export", "word"):
            self.request(viewer, matter + "/revisions/1/" + kind, 403)
        for token in (editor, reviewer, tokens["admin"]):
            self.assertTrue(self.request(token, matter + "/revisions/1/export").startswith(b"PK"))
        decide = dict(actor="False reviewer", revision=1, snapshot_sha256=first["data"]["report"]["snapshot_sha256"],
                      unit="MSA:8.1", action="select_draft", version="v2", reason="Keep the illustrative floor.")
        for token in (viewer, editor):
            self.request(token, matter + "/decisions", 403, decide)
        second = self.request(reviewer, matter + "/decisions", 201, decide)
        self.assertEqual(second["actor"], "sample-reviewer")
        self.assertEqual(second["data"]["history"][-1]["reviewer"], "sample-reviewer")
        counter = dict(actor="Spoofed actor", revision=2, counter=first["data"]["report"]["versions"]["v1"])
        for token in (viewer, reviewer):
            self.request(token, matter + "/counter", 403, counter)
        third = self.request(editor, matter + "/counter", 201, counter)
        self.assertEqual(third["actor"], "sample-editor")
        self.assertEqual(len(self.request(viewer, matter + "/history")), 3)
        self.assertEqual(self.request(tokens["admin"], BASE, 201, demo)["actor"], "sample-admin")

    def test_one_matter_only_across_all_roles(self):
        owner = self.server.token
        demo = self.request(owner, "/api/v1/demo")
        first = self.request(owner, BASE, 201, demo)
        second = self.request(owner, BASE, 201, dict(demo, title="Unrelated matter"))
        allowed = BASE + "/" + first["id"]
        denied = BASE + "/" + second["id"]
        prior = None
        for role in ("viewer", "editor", "reviewer", "admin"):
            args = ("grant", "--user", "Limited", "--role", role, "--matter-id", first["id"])
            token = self.admin(*args)["token"]
            if prior:
                self.request(prior, BASE, 403)
            prior = token
            self.assertEqual(self.request(token, SESSION)["matter_id"], first["id"])
            self.assertEqual(self.request(token, BASE), self.request(owner, allowed + "/history"))
            self.assertEqual(self.request(token, allowed), first)
            self.assertEqual(self.request(token, allowed + "/revisions/1"), first)
            self.assertEqual(self.request(token, allowed + "/history"), self.request(owner, allowed + "/history"))
            self.request(token, BASE, 403, demo)
            self.request(token, allowed + "/revisions/1/export", 403 if role == "viewer" else 200)
            for path in ("", "/history", "/revisions/1", "/revisions/1/export", "/revisions/1/word"):
                self.assertEqual(self.request(token, denied + path, 404),
                                 self.request(token, BASE + "/" + "0"*32 + path, 404))
            for path in ("/counter", "/decisions"):
                self.request(token, denied + path, 404, {})
            self.request(token.split(".")[1], BASE, 403)
            self.request(second["id"] + "." + token.split(".")[1], BASE, 403)
        choice = dict(revision=1, snapshot_sha256=first["data"]["report"]["snapshot_sha256"],
                      unit="MSA:8.1", action="select_draft", version="v2", reason="Keep minimum")
        updated = self.request(token, allowed + "/decisions", 201, choice)
        self.assertEqual(updated["actor"], "Limited")
        self.assertEqual(self.request(owner, denied), second)
        self.assertEqual(len(self.request(owner, BASE)), 2)
        self.admin("revoke", "--user", "Limited")
        self.request(token, allowed, 403)

    def test_revocation_rotation_and_cross_root(self):
        grant_args = ("grant", "--user", "Alice", "--role", "editor")
        token = self.admin(*grant_args)["token"]
        self.assertEqual(self.request(token, SESSION), {"user": "Alice", "role": "editor", "encrypted": False})
        other = Store(self.parent / "other")
        outside = grant(other, "Alice", "admin")
        self.request(outside, SESSION, 403)
        self.request(outside, BASE, 403)
        self.assertIsNone(authenticate(other, token))
        new_token = self.admin(*grant_args)["token"]
        self.request(token, SESSION, 403)
        self.request(token, BASE, 403, {})
        self.assertEqual(self.request(new_token, BASE), [])
        self.assertEqual(self.admin("revoke", "--user", "Alice"), {"revoked": "Alice"})
        self.request(new_token, BASE, 403)
        self.request(new_token, SESSION, 403)
        self.assertEqual(authenticate(other, outside), ("Alice", "admin"))
        revoke(other, "Alice")

    def test_backup_restore_and_migration_commands(self):
        legacy = self.parent / "old"
        record = Store(legacy, _create_version=1).create("Synthetic", {}, "A")
        migrated = self.admin("migrate", "--destination", str(self.parent / "rollback"), root=legacy)
        self.assertEqual(migrated["schema"], 2)
        snapshot = self.parent / "snapshot"
        result = self.admin("backup", "--destination", str(snapshot), root=legacy)
        self.assertEqual(result["matters"], 1)
        recovered = self.parent / "recovered"
        self.assertEqual(self.admin("restore", "--destination", str(recovered), root=snapshot), result)
        self.assertEqual(Store(recovered).get(record["id"]), record)

    def test_admin_rejects_incompatible_arguments(self):
        for args in [("grant", "--user", "A"), ("grant", "--role", "editor"),
                     ("revoke", "--user", "A", "--role", "editor"),
                     ("backup",), ("migrate", "--destination", "dest", "--user", "A"),
                     ("restore", "--destination", "dest", "--role", "editor")]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.admin(*args)
        with self.assertRaises(ValueError):
            self.admin("grant", "--user", "A", "--role", "editor", root=self.parent / "missing")
        with redirect_stderr(StringIO()), self.assertRaises(SystemExit) as failure:
            self.admin("grant", "--user", "A", "--role", "unknown")
        self.assertEqual(failure.exception.code, 2)
