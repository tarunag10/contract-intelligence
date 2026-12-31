"""Synthetic controls for exact-scope comparison."""
import copy
import unittest
from hashlib import sha256

from contract_intelligence.draft_validation import proposal_digest, validate_draft


def sample():
    source = "8.1 £10 paid\r\n8.2 £10 paid"
    scope = {
        "matter_id": "M01", "source_id": "COM-01", "revision": 1,
        "sha256": sha256(source.encode()).hexdigest(),
        "units": {"8.1": [0, 12]},
    }
    patch = {"patch_id": "P8", "issue_id": "I8", "target": "8.1",
             "operation": "replace_text", "before": "£10", "after": "£60"}
    return {"scope": scope, "source": source, "candidate": source.replace("£10", "£60", 1),
            "patches": [patch], "eligible": {"P8": proposal_digest(scope, patch)}}


class DraftValidationTests(unittest.TestCase):
    def setUp(self):
        self.data = sample()

    def check_blocked(self, code):
        report = validate_draft(self.data)
        self.assertFalse(report["valid"])
        self.assertIn(code, report["blockers"])
        self.assertNotIn("£", str(report))

    def test_scoped_round_trip(self):
        before = copy.deepcopy(self.data)
        report = validate_draft(self.data)
        self.assertEqual(before, self.data)
        self.assertTrue(report["valid"])
        self.assertFalse(report["external_action_authorised"])
        self.assertEqual([4, 7], report["edits"][0]["range"])

    def test_other_changes(self):
        for candidate in ["8.1 £60 paid\r\n8.2 £60 paid", self.data["source"], self.data["candidate"].replace("\r", "")]:
            self.data["candidate"] = candidate
            self.check_blocked("candidate_mismatch")

    def test_stale_source(self):
        self.data["source"] += "x"
        self.check_blocked("source_hash_mismatch")

    def test_digest_binds_scope_and_patch(self):
        for key, field, value in [
            ("scope", "matter_id", "M02"), ("scope", "source_id", "COM-02"),
            ("scope", "revision", 2), ("scope", "units", {"8.1": [0, 10]}),
            ("patch", "after", "£61"), ("patch", "issue_id", "I9")
        ]:
            self.data = sample()
            (self.data["scope"] if key == "scope" else self.data["patches"][0])[field] = value
            self.check_blocked("proposal_digest_mismatch")

    def test_unselected(self):
        self.data["eligible"] = {}
        self.check_blocked("ineligible_patch")

    def test_omitted_patch(self):
        self.data["eligible"]["P9"] = "a" * 64
        self.check_blocked("missing_patch")

    def test_wrong_unit(self):
        self.data["patches"][0]["target"] = "8.2"
        self.check_blocked("outside_scope")

    def test_nonunique_in_unit_including_overlaps(self):
        for text, anchor in [("aaa", "aa"), ("£10 £10", "£10")]:
            self.data["scope"].update(sha256=sha256(text.encode()).hexdigest(), units={"8.1": [0, len(text)]})
            self.data["source"] = text
            patch = self.data["patches"][0]
            patch["before"] = anchor
            self.data["eligible"]["P8"] = proposal_digest(self.data["scope"], patch)
            self.check_blocked("ambiguous_anchor")

    def test_disjoint_changes_use_original_offsets(self):
        second = dict(self.data["patches"][0], patch_id="P9", before="paid", after="paid or payable")
        self.data["patches"].insert(0, second)
        self.data["eligible"]["P9"] = proposal_digest(self.data["scope"], second)
        self.data["candidate"] = self.data["candidate"].replace("paid", second["after"], 1)
        self.assertTrue(validate_draft(self.data)["valid"])
        second["before"] = "10 paid"
        self.data["eligible"]["P9"] = proposal_digest(self.data["scope"], second)
        self.check_blocked("overlapping_edits")

    def test_no_anchor(self):
        patch = self.data["patches"][0]
        patch["before"] = "not here"
        self.data["eligible"]["P8"] = proposal_digest(self.data["scope"], patch)
        self.check_blocked("missing_anchor")

    def test_invalid_shapes(self):
        bad = [None, {}, dict(self.data, approve=True), dict(self.data, patches=[]),
               dict(self.data, patches=self.data["patches"] * 2)]
        for unit in [[True, 10], [1, 1], [0, 100], [-1, 1]]:
            bad.append(dict(self.data, scope=dict(self.data["scope"], units={"8.1": unit})))
        for fields in [{"approved": True}, {"operation": "insert"}, {"before": ""}, {"after": "£10"}]:
            bad.append(dict(self.data, patches=[dict(self.data["patches"][0], **fields)]))
        for data in bad:
            with self.assertRaises(ValueError):
                validate_draft(data)
