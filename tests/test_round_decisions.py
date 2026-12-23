"""Fictional M01 draft selection invariants."""
from copy import deepcopy
from itertools import product
import unittest

from contract_intelligence.round_decisions import resolve_decisions


SHA = "1" * 64
MSA = "MSA:8.1"
SLA = "SLA:2.2"
CHANGES = [
    {"unit": MSA, "v1": "8.1 Paid", "v2": "8.1 Floor", "v3": "8.1 Paid", "state": "withdrawn"},
    {"unit": SLA, "v1": "2.2 Credit", "v2": "2.2 Credit", "v3": "2.2 Exclusive", "state": "new"},
]


def event(key="D1", unit=MSA, version="v2", action="select_draft", supersedes=None):
    return {"id": key, "unit": unit, "version": version, "action": action, "supersedes": supersedes,
            "reviewer": "Reviewer-1", "reason": "Reviewed alternatives", "snapshot_sha256": SHA}


class RoundDecisionTests(unittest.TestCase):
    def blocked(self, rows, changes=CHANGES, digest=SHA):
        result = resolve_decisions(changes, rows, digest)
        self.assertTrue(result["blockers"])
        self.assertEqual(result["selections"], {})
        self.assertFalse(result["external_action_authorised"])
        return " ".join(result["blockers"])

    def test_explicit_units_and_draft_only(self):
        for a, b in product(("v1", "v2", "v3"), repeat=2):
            history = [event(version=a), event("D2", SLA, b)]
            before = deepcopy(history)
            result = resolve_decisions(CHANGES, history, SHA)
            self.assertEqual(history, before)
            self.assertEqual(result["blockers"], [])
            self.assertEqual(result["selections"], {MSA: a, SLA: b})
            self.assertTrue(result["draft_only"])
            self.assertFalse(result["external_action_authorised"])

    def test_no_silent_fallback_and_no_partial_output(self):
        self.blocked([])
        self.blocked([event()])
        reject = event("D2", SLA, "v3", "reject_counter")
        self.assertIn("reject_counter", self.blocked([event(), reject]))
        more = event("D3", MSA, None, "needs_more_facts", "D1")
        self.assertIn("needs_more_facts", self.blocked([event(), reject, more]))
        extra = [event("D4", SLA, "v1", supersedes="D2"), event("D5", supersedes="D3")]
        result = resolve_decisions(CHANGES, [event(), reject, more] + extra, SHA)
        self.assertEqual(result["selections"], {MSA: "v2", SLA: "v1"})

    def test_supersede_stale_by_fresh_choice(self):
        rows = [dict(event(), snapshot_sha256="2"*64), event("D2", SLA)]
        self.assertIn("stale", self.blocked(rows))
        rows.append(event("D3", supersedes="D1"))
        self.assertFalse(resolve_decisions(CHANGES, rows, SHA)["blockers"])
        self.assertIn("stale", self.blocked(rows, digest="3"*64))

    def test_duplicate_fork_and_scope(self):
        rows = [event(), event("D2", SLA)]
        for extra in (event(), event("D2"), event("D3"), event("D3", supersedes="D2"),
                      event("D3", supersedes="future"), event("D3", unit="MSA:8.4")):
            self.blocked(rows + [extra])
        self.blocked(rows + [event("D3", supersedes="D1"), event("D4", supersedes="D1")])

    def test_hostile_and_ambiguous_records(self):
        for field, value in (("approved", True), ("id", []), ("reviewer", None), ("reason", "  "),
                             ("action", "approve"), ("version", "v4"), ("version", None),
                             ("action", "needs_more_facts"), ("action", "reject_counter"),
                             ("snapshot_sha256", "f"*63), ("unit", {})):
            with self.subTest(field=field):
                self.blocked([dict(event(), **{field: value}), event("D2", SLA)])
        for bad in [None, {}, [None], [dict(event(), reason="x"*5000)]]:
            self.blocked(bad)
        for changes in ([], [None], CHANGES + CHANGES, [dict(CHANGES[0], v1="")],
                        [dict(CHANGES[0], v2=CHANGES[0]["v1"])]):
            self.blocked([event()], changes)
        self.blocked([event(), event("D2", SLA)], digest="x")
