"""Exercise persistence boundaries independently of the filesystem implementation."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from contract_intelligence.workspace_service import create, decide, demo, revise
from contract_intelligence.workspace_store import ConflictError, Store


class MemoryStore:
    def __init__(self):
        self.rows = []

    def create(self, title, data, actor):
        self.title = title
        return self.append("m01", 0, data, actor)

    def get(self, matter_id):
        return self.rows[-1]

    def append(self, matter_id, expected, data, actor):
        if expected != len(self.rows):
            raise ConflictError("concurrent change")
        row = {"id": matter_id, "revision": expected + 1, "actor": actor, "title": self.title,
               "data": json.loads(json.dumps(data, allow_nan=False))}
        self.rows.append(row)
        return row


class WorkspaceServiceTests(unittest.TestCase):
    def setUp(self):
        self.store = MemoryStore()
        self.initial = create(self.store, demo())

    def choice(self, **kwargs):
        row = self.store.get("m01")
        return dict({"actor": "Reviewer", "revision": row["revision"],
                     "snapshot_sha256": row["data"]["report"]["snapshot_sha256"],
                     "unit": "MSA:8.1", "action": "select_draft", "version": "v2",
                     "reason": "Keep the requested minimum."}, **kwargs)

    def update(self, counter):
        return revise(self.store, "m01", {"actor": "Reviewer", "revision": len(self.store.rows),
                                          "counter": counter})["data"]

    def test_demo_and_explicit_choices(self):
        first = self.initial["data"]
        self.assertEqual(set(first), {"request", "counter", "history", "report"})
        self.assertNotIn("v4", first["report"]["versions"])
        self.assertEqual(set(first["report"]["risks"]), {"floor_removed", "exclusive_remedy", "measurement_date"})
        for action, version in [("reject_counter", "v3"), ("needs_more_facts", None), ("select_draft", "v2")]:
            row = decide(self.store, "m01", self.choice(action=action, version=version))
            self.assertNotIn("v4", row["data"]["report"]["versions"])
        result = decide(self.store, "m01", self.choice(unit="SLA:2.2", version="v1"))["data"]
        self.assertEqual(first["history"], [])
        a, b, c, d = result["history"]
        self.assertEqual([x["supersedes"] for x in (a, b, c, d)], [None, a["id"], b["id"], None])
        self.assertEqual(len({x["id"] for x in result["history"]}), 4)
        self.assertIn("v4", result["report"]["versions"])
        self.assertFalse(result["report"]["external_action_authorised"])

    def test_stale_and_concurrent_writes_do_not_append(self):
        stale = self.choice()
        decide(self.store, "m01", stale)
        with self.assertRaises(ConflictError):
            decide(self.store, "m01", stale)
        with self.assertRaises(ConflictError):
            decide(self.store, "m01", self.choice(snapshot_sha256="0" * 64))
        with patch.object(self.store, "append", side_effect=ConflictError("race")):
            with self.assertRaises(ConflictError):
                decide(self.store, "m01", self.choice())
        self.assertEqual(len(self.store.rows), 2)

    def test_revise_retains_stale_and_requires_review_after_restore(self):
        decide(self.store, "m01", self.choice())
        decide(self.store, "m01", self.choice(unit="SLA:2.2", version="v1"))
        counter = demo()["counter"]
        counter["SLA"] = counter["SLA"].replace("sole and exclusive", "only")
        changed = self.update(counter)
        self.assertEqual(len(changed["history"]), 2)
        self.assertIn("MSA:8.1: stale decision", changed["report"]["blockers"])
        self.assertNotIn("v4", changed["report"]["versions"])
        restored = self.update(demo()["counter"])
        self.assertNotIn("v4", restored["report"]["versions"])

    def test_reject_inserted_authority_or_bad_choices(self):
        for edit in ({"history": []}, {"approved": True}, {"action": "approve"}, {"unit": "SOW:2.1"},
                     {"reason": " "}, {"version": "v4"}, {"actor": None}, {"revision": True},
                     {"action": "needs_more_facts"}, {"supersedes": None}, {"id": "custom"}):
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                decide(self.store, "m01", self.choice(**edit))
        with self.assertRaises(ValueError):
            create(self.store, dict(demo(), history=[]))
        with self.assertRaises(ValueError):
            revise(self.store, "m01", dict(actor="A", revision=1, counter={}, history=[]))
        self.assertEqual(len(self.store.rows), 1)

    @unittest.skipUnless(os.name == "posix", "workspace requires POSIX")
    def test_reopen_and_reconcile_withdrawn_unit(self):
        with TemporaryDirectory() as private:
            path = Path(private) / "workspace"
            store = Store(path)
            first = create(store, demo())
            key = first["id"]
            chosen = decide(store, key, self.choice(unit="SLA:2.2", version="v1"))
            counter = dict(first["data"]["counter"], SLA=first["data"]["report"]["versions"]["v1"]["SLA"])
            revised = revise(store, key, {"actor": "Reviewer", "revision": 2, "counter": counter})
            reopened = Store(path)
            self.assertEqual(reopened.get(key), revised)
            self.assertEqual(reopened.get(key, 2), chosen)
            self.assertEqual(revised["data"]["history"], chosen["data"]["history"])
            self.assertEqual(revised["data"]["report"]["history"], [])
            payload = self.choice(revision=3, snapshot_sha256=revised["data"]["report"]["snapshot_sha256"])
            resolved = decide(reopened, key, payload)
            self.assertIn("v4", resolved["data"]["report"]["versions"])
            self.assertEqual(len(resolved["data"]["history"]), 2)
