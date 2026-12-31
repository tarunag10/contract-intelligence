import copy
import hashlib
import unittest

from contract_intelligence.executed import reconcile


class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.example = reconcile({"action": "example"})
        self.execution = self.example["execution"]

    def blocked(self, payload):
        result = reconcile(payload)
        self.assertEqual(result["status"], "blocked")
        self.assertIsNone(result["operative"])
        self.assertTrue(result["blockers"])
        self.assertFalse(result["external_action_authorised"])

    def test_historical_boundaries_and_anchors(self):
        snapshot = copy.deepcopy(self.example)
        sources = {(d["id"], d["version"]): d["text"] for d in self.example["documents"]}
        self.blocked(dict(self.example, as_of="2027-01-04"))
        for day, term, applied in [("01-05", 30, 1), ("02-28", 30, 1), ("03-01", 21, 2),
                                   ("06-30", 21, 2), ("07-01", 14, 3)]:
            result = reconcile(dict(self.example, as_of="2027-" + day))
            self.assertEqual(result["status"], "draft")
            self.assertIn(f"within {term} days", result["operative"]["text"])
            self.assertEqual([r["state"] for r in result["rows"]], ["applied"] * applied + ["future"] * (3-applied))
            self.assertFalse(result["execution_authenticated"])
            previous = sources[("MSA", "proposal")]
            for row in result["rows"]:
                quote = row["evidence"]
                self.assertEqual(sources[(quote["id"], quote["version"])][quote["start"]:quote["end"]], quote["quote"])
                change = row["changes"][0]
                self.assertEqual(previous[change["base_start"]:change["base_end"]], change["before"])
                signed = sources[(row["id"], row["version"])]
                self.assertEqual(signed[change["signed_start"]:change["signed_end"]], change["after"])
                previous = previous.replace(change["before"], change["after"])
                self.assertEqual(hashlib.sha256(previous.encode()).hexdigest(), row["result_sha256"])
        self.assertEqual(snapshot, self.example)

    def test_missing_duplicate_and_unaccounted(self):
        docs = self.example["documents"]
        for pack in (docs[:-1], docs + docs, docs[1:], docs + [dict(docs[0], id="OTHER")]):
            self.blocked(dict(self.example, documents=pack))

    def test_stale_hash_or_reference_blocks_even_future_replay(self):
        for key in ("base_sha256", "base_version", "result_sha256", "sha256"):
            altered = copy.deepcopy(self.example)
            altered["execution"]["amendments"][1][key] = "a" * 64
            self.blocked(altered)

    def test_unlisted_change_and_duplicate_target(self):
        self.blocked(dict(self.example, execution=dict(self.execution, changes=[])))
        self.execution["changes"] *= 2
        self.blocked(self.example)

    def test_ambiguous_anchor_and_missing_replacement(self):
        for key, text in (("before", "the"), ("after", "Unsupported wording.")):
            altered = copy.deepcopy(self.example)
            altered["execution"]["amendments"][0]["changes"][0][key] = text
            self.blocked(altered)

    def test_evidence_binding(self):
        self.execution["evidence"]["quote"] = "Execution recorded"
        self.blocked(self.example)
        self.execution["evidence"] = None
        self.blocked(self.example)

    def test_replay_order_and_effective_date(self):
        amendments = self.execution["amendments"]
        amendments.reverse()
        self.blocked(self.example)
        amendments.reverse()
        amendments[1]["effective_on"] = amendments[0]["effective_on"]
        self.blocked(self.example)

    def test_unknown_and_invalid_fields(self):
        with self.assertRaises(ValueError):
            reconcile(dict(self.example, sign=True))
        with self.assertRaises(ValueError):
            reconcile(dict(self.example, as_of="2027-02-29"))
