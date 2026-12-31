"""No source retrieval or legal opinion. Text, dates and reviewer IDs are fictional."""
from copy import deepcopy
import json
import unittest
from unittest.mock import patch

from contract_intelligence.jurisdiction import MODULES
from contract_intelligence.source_review import review


class SourceReviewTests(unittest.TestCase):
    def setUp(self):
        self.item = review({"action": "example"})
        self.source = self.item["source"]
        self.record = self.item["review"]

    def blocked(self, reason):
        result = review(self.item)
        self.assertIn(reason, result["blockers"])
        self.assertEqual(result["status"], "blocked")
        self.assertFalse(result["current_law_verified"])
        return result

    def test_example_is_offline_and_never_clearance(self):
        before = deepcopy(self.item)
        with patch("socket.socket.connect", side_effect=AssertionError("network")):
            report = review(self.item)
        self.assertEqual(before, self.item)
        self.assertEqual(report["status"], "recorded_for_review")
        self.assertEqual(report["blockers"], [])
        self.assertFalse(report["current_law_verified"])
        self.assertFalse(report["external_action_authorised"])
        self.assertIn("PB-LIAB-CAP", report["impact"]["candidate_clauses"])
        self.assertIn("COM-01", report["impact"]["candidate_forms"])
        self.assertFalse(report["impact"]["automatic_updates"])
        json.dumps(report, allow_nan=False)

    def test_exact_evidence(self):
        self.source["url"] += "#changed"
        self.source["pinpoint"] += " "
        self.blocked("url_mismatch")
        self.blocked("pinpoint_mismatch")
        self.source["quote"] = "a passage not in the extract"
        self.blocked("quote_mismatch")
        self.source["extract"] = "aaa"
        self.source["quote"] = "aa"
        self.blocked("quote_ambiguous")
        self.source["extract"] = ""
        self.blocked("missing_extract")

    def test_attestation_bound_to_content_and_review(self):
        for key, value in (("version", "another"), ("proposition", "Changed"), ("extract", "Different")):
            original = self.source[key]
            self.source[key] = value
            self.blocked("review_fingerprint_mismatch")
            self.source[key] = original
        self.record["reviewer"] = "Someone Else"
        self.blocked("review_fingerprint_mismatch")
        self.record["reviewer"] = "  " + self.record["author"].upper() + " "
        self.blocked("reviewer_not_independent")
        self.record["decision"] = "pending"
        self.blocked("review_pending")

    def test_date_edges(self):
        self.item["as_of"] = self.record["review_by"]
        self.assertEqual(review(self.item)["blockers"], [])
        self.item["as_of"] = "2035-01-01"
        self.blocked("stale_review")
        self.blocked("expired_source")
        self.item["as_of"] = "2000-01-01"
        self.blocked("not_yet_effective")
        self.blocked("future_review")
        self.source["expires_on"] = self.source["effective_from"]
        self.blocked("invalid_effective_window")
        self.record["reviewed_on"] = "2000-01-01"
        self.blocked("review_predates_observation")
        self.item["as_of"] = "2027-02-29"
        with self.assertRaises(ValueError):
            review(self.item)

    def test_change_and_reviewer_recheck(self):
        initial = review(self.item)
        self.item["previous"] = deepcopy(self.source)
        self.source["extract"] += " Additional fictional sentence."
        self.assertEqual(self.blocked("supersession_mismatch")["change"]["event"], "substantive_candidate")
        self.source["supersedes_sha256"] = initial["source_sha256"]
        self.blocked("version_reused")
        self.source["version"] = "new-version"
        self.record["fingerprint"] = self.blocked("review_fingerprint_mismatch")["fingerprint"]
        self.assertFalse(review(self.item)["blockers"])
        self.source["extract"] = self.item["previous"]["extract"] + " "
        self.assertEqual(self.blocked("review_fingerprint_mismatch")["change"]["event"], "whitespace_only")
        self.source["extract"] = ""
        self.assertEqual(self.blocked("missing_extract")["change"]["event"], "unavailable")
        self.item["previous"] = None
        self.blocked("missing_predecessor")

    def test_conflicts_and_withdrawal_even_with_new_fingerprint(self):
        self.source.update(status="withdrawn", conflicts=["Other instrument section 1"])
        self.record["fingerprint"] = review(self.item)["fingerprint"]
        self.blocked("source_withdrawn")
        self.blocked("unresolved_conflict")

    def test_all_module_links_and_nonlegislative_limits(self):
        for key, module in MODULES.items():
            self.item["id"] = key
            self.source.update(url=module["url"], pinpoint=module["pinpoint"])
            result = review(self.item)
            self.assertFalse(result["current_law_verified"])
            if module["kind"] != "legislation":
                self.assertIn("primary_text_check_required", result["blockers"])

    def test_unknown_fields_and_bad_types(self):
        for bad in (None, {}, dict(self.item, approved=True), dict(self.item, id=[]),
                    dict(self.item, source=dict(self.source, conflicts=True)),
                    dict(self.item, source=dict(self.source, quote="x"*501)),
                    dict(self.item, review=dict(self.record, decision="approved")),
                    dict(self.item, review=dict(self.record, reviewer=[None]))):
            with self.assertRaises(ValueError):
                review(bad)

    def test_effective_and_expiry_boundaries(self):
        self.source["effective_from"] = self.item["as_of"]
        self.record["fingerprint"] = review(self.item)["fingerprint"]
        self.assertEqual(review(self.item)["blockers"], [])
        self.item["as_of"] = self.source["expires_on"]
        self.blocked("expired_source")
        self.source["expires_on"] = None
        self.blocked("missing_expires_on")

    def test_pending_and_incomplete_sources(self):
        self.record.update(decision="pending", reviewed_on=None)
        self.source.update(status="unknown", observed_on="", quote="", proposition=" ")
        for reason in ("review_pending", "missing_reviewed_on", "source_unknown", "missing_observed_on",
                       "missing_quote", "missing_proposition"):
            self.blocked(reason)
