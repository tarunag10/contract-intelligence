import unittest

from contract_intelligence.chronology import build_chronology
from contract_intelligence.completeness import check_completeness
from contract_intelligence.cross_references import resolve_references
from contract_intelligence.issue_precedence import resolve_issues
from contract_intelligence.quote_verifier import verify_quotes

DRAFT_KEYS = {
    "human_approval_required": True,
    "external_action_authorised": False,
    "draft_only": True,
}


class QuoteVerifierTests(unittest.TestCase):
    def _assert_flags(self, result):
        for key, value in DRAFT_KEYS.items():
            self.assertEqual(result[key], value)

    def test_exact_and_whitespace_normalised_quotes(self):
        text = "The Supplier shall pay\n   the fees within 30 days."
        payload = {
            "documents": [{"document_id": "D1", "text": text}],
            "findings": [
                {"key": "a", "evidence": [{"document_id": "D1", "locator": "quote:The Supplier shall pay", "quote": "The Supplier shall pay"}]},
                {"key": "b", "evidence": [{"document_id": "D1", "quote": "pay the fees within 30 days."}]},
            ],
        }
        result = verify_quotes(payload)
        self._assert_flags(result)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["counts"]["matched_exact"], 1)
        self.assertEqual(result["counts"]["matched_normalized"], 1)

    def test_changed_quote_is_missing(self):
        payload = {
            "documents": [{"document_id": "D1", "text": "The cap is GBP 1,000,000."}],
            "findings": [{"key": "cap", "evidence": [{"document_id": "D1", "quote": "The cap is GBP 2,000,000."}]}],
        }
        result = verify_quotes(payload)
        self.assertEqual(result["status"], "review_required")
        self.assertEqual(result["counts"]["missing"], 1)
        self.assertEqual(result["citations"][0]["status"], "missing")

    def test_whitespace_normalisation_does_not_change_digits(self):
        payload = {
            "documents": [{"document_id": "D1", "text": "The cap is GBP 1,000,000."}],
            "findings": [{"key": "cap", "evidence": [{"document_id": "D1", "quote": "The cap is GBP 7,000,000."}]}],
        }
        result = verify_quotes(payload)
        self.assertEqual(result["counts"]["missing"], 1)
        self.assertEqual(result["counts"]["matched_normalized"], 0)

    def test_repeated_quote_without_locator_is_ambiguous_with_page_locator_ok(self):
        text = "Notice must be in writing. Clause 9 applies.\nNotice must be in writing. Clause 12 applies."
        payload = {
            "documents": [
                {
                    "document_id": "D1",
                    "text": text,
                    "pages": [{"page": 1, "text": "Notice must be in writing."}, {"page": 2, "text": "Notice must be in writing."}],
                }
            ],
            "findings": [
                {"key": "a", "evidence": [{"document_id": "D1", "locator": "quote:Notice must be in writing.", "quote": "Notice must be in writing."}]},
                {"key": "b", "evidence": [{"document_id": "D1", "locator": "page:1", "quote": "Notice must be in writing."}]},
            ],
        }
        result = verify_quotes(payload)
        self.assertEqual(result["counts"]["ambiguous"], 1)
        self.assertEqual(result["counts"]["matched_exact"], 1)

    def test_max_length_missing_document_and_no_quote(self):
        payload = {
            "documents": [{"document_id": "D1", "text": "short text"}],
            "findings": [
                {"key": "long", "evidence": [{"document_id": "D1", "quote": "x" * 501}]},
                {"key": "doc", "evidence": [{"document_id": "D9", "quote": "short"}]},
                {"key": "none", "evidence": [{"document_id": "D1", "locator": "page:1"}]},
            ],
        }
        result = verify_quotes(payload)
        self.assertEqual(result["counts"]["overlong"], 1)
        self.assertEqual(result["counts"]["missing_document"], 1)
        self.assertEqual(result["counts"]["paraphrased_or_unsupported"], 1)

    def test_handoffs_are_checked(self):
        payload = {
            "documents": [{"document_id": "D1", "text": "Confidential information means all data."}],
            "handoffs": [{"agent_id": "clause-analysis", "findings": [{"key": "x", "evidence": [{"document_id": "D1", "quote": "Confidential information means all data."}]}]}],
        }
        result = verify_quotes(payload)
        self.assertEqual(result["counts"]["matched_exact"], 1)


class CrossReferenceTests(unittest.TestCase):
    def test_resolves_refs_and_finds_broken_and_self(self):
        text = """1. Definitions
1.1 "Services" has the meaning in clause 5.2.
2. Payment
2.1 Payment is due under clause 1.1 and clause 9.9.
3. Notices
3.1 Notices follow clause 3.1.
5.2 Liability
The cap is set out here.
Schedule 1
Services are described in Schedule 2.
"""
        result = resolve_references({"documents": [{"document_id": "D1", "text": text}]})
        self.assertEqual(result["human_approval_required"], True)
        self.assertEqual(result["external_action_authorised"], False)
        self.assertEqual(result["draft_only"], True)
        self.assertEqual(result["counts"]["broken"], 2)  # clause 9.9 and Schedule 2
        self.assertGreaterEqual(result["counts"]["self_references"], 1)
        self.assertTrue(any(r["token"] == "clause 5.2" for r in result["resolved"]))
        self.assertTrue(any(f["kind"] == "broken_reference" for f in result["findings"]))

    def test_detects_cycle(self):
        text = """1. First clause 2
2. Second clause 1
"""
        result = resolve_references({"documents": [{"document_id": "D1", "text": text}]})
        self.assertGreaterEqual(result["counts"]["circular"], 1)
        self.assertIn("circular_reference", [f["kind"] for f in result["findings"]])

    def test_unreadable_document_is_unverified(self):
        result = resolve_references({"documents": [{"document_id": "D1", "state": "incomplete"}]})
        self.assertEqual(result["status"], "review_required")
        self.assertEqual(result["findings"][0]["kind"], "unreadable_document")


class IssuePrecedenceTests(unittest.TestCase):
    def _finding(self, key, risk, value):
        return {"key": key, "risk_levels": [risk], "value": value, "evidence": [{"document_id": "D1", "locator": "line:1"}]}

    def test_cap_and_indemnity_group_with_risk_primary(self):
        payload = {
            "findings": [
                self._finding("risk.liability_cap", "R3", "cap"),
                self._finding("risk.indemnity", "R4", "indemnity"),
                self._finding("notice.method", "R2", "notice"),
            ]
        }
        result = resolve_issues(payload)
        self.assertEqual(result["counts"]["groups"], 1)
        group = result["groups"][0]
        self.assertEqual(group["primary"]["key"], "risk.indemnity")
        self.assertEqual(group["related"][0]["finding"]["key"], "risk.liability_cap")
        self.assertEqual(len(result["ungrouped"]), 1)
        self.assertIn("evidence", group["primary"])
        self.assertEqual(result["human_approval_required"], True)

    def test_equal_risk_prefers_rule_side(self):
        payload = {
            "findings": [
                self._finding("risk.liability_cap", "R3", "cap"),
                self._finding("risk.liability_exclusion", "R3", "exclusion"),
            ]
        }
        result = resolve_issues(payload)
        self.assertEqual(result["groups"][0]["primary"]["key"], "risk.liability_exclusion")

    def test_no_overlap_keeps_all_ungrouped(self):
        payload = {
            "findings": [
                self._finding("risk.liability_cap", "R3", "cap"),
                self._finding("clause.definition_conflict", "R2", "definition"),
            ]
        }
        result = resolve_issues(payload)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["counts"]["groups"], 0)
        self.assertEqual(result["counts"]["ungrouped"], 2)

    def test_duplicate_key_groups(self):
        payload = {"findings": [self._finding("risk.liability_cap", "R3", "a"), self._finding("risk.liability_cap", "R2", "b")]}
        result = resolve_issues(payload)
        self.assertEqual(result["counts"]["groups"], 1)
        self.assertEqual(result["groups"][0]["primary"]["value"], "a")


class CompletenessTests(unittest.TestCase):
    def test_complete_set_and_exact_quote_bounded(self):
        text = """GOVERNING LAW
This agreement is governed by the laws of England and Wales.
The courts of England and Wales have jurisdiction.
Notices must be in writing.
Liability is capped at GBP 100,000.
The Supplier shall indemnify the Customer.
Confidential information must be kept secret.
Personal data is processed under UK GDPR.
Either party may terminate on 30 days' notice.
No party is liable for force majeure events.
Neither party may assign without consent.
This is the entire agreement.
No amendment is valid unless in writing.
This agreement may be signed in counterparts.
Signed by the parties.
"""
        result = check_completeness({"documents": [{"document_id": "D1", "text": text}]})
        self.assertEqual(result["counts"]["missing"], 0, result["missing"])
        self.assertEqual(result["counts"]["found"], 14)
        self.assertTrue(all(c["confidence"] == "high" for c in result["found"]))
        self.assertTrue(all(len(c["quote"]) <= 500 for c in result["found"]))

    def test_incomplete_and_missing_document(self):
        payload = {
            "documents": [
                {"document_id": "D1", "text": "This agreement is governed by the laws of England and Wales."},
                {"document_id": "D2", "state": "missing"},
            ]
        }
        result = check_completeness(payload)
        self.assertEqual(result["status"], "review_required")
        self.assertGreater(result["counts"]["missing"], 0)
        self.assertEqual(result["counts"]["unreadable_documents"], 1)
        self.assertEqual(result["missing"][0]["confidence"], "medium")
        self.assertEqual(result["gaps"][0]["confidence"], "unverified")

    def test_no_readable_documents_confidence_unverified(self):
        result = check_completeness({"documents": []})
        self.assertEqual(result["counts"]["found"], 0)
        self.assertTrue(all(m["confidence"] == "unverified" for m in result["missing"]))
        self.assertEqual(result["human_approval_required"], True)
        self.assertEqual(result["external_action_authorised"], False)


class ChronologyTests(unittest.TestCase):
    def test_timeline_sort_and_explicit_amendment(self):
        payload = {
            "documents": [
                {"document_id": "D3", "title": "Order Form", "type": "order_form", "date": "2026-03-01", "text": "The fees are amended."},
                {"document_id": "D1", "title": "Master Services Agreement", "type": "master_agreement", "date": "2026-01-01", "version": "1.0", "text": "Clause 5.2 sets the cap."},
                {"document_id": "D2", "title": "First Amendment", "type": "amendment", "date": "2026-02-01", "text": "This document amends clause 5.2 and replaces Schedule 1.", "supersedes": ["D1"]},
            ]
        }
        result = build_chronology(payload)
        self.assertEqual([t["document_id"] for t in result["timeline"]], ["D1", "D2", "D3"])
        self.assertEqual(result["counts"]["overrides"], 3)  # supersedes + two text amendments
        self.assertTrue(any(o["basis"] == "explicit_supersedes" for o in result["overrides"]))
        self.assertTrue(any(o.get("target_clause") == "clause 5.2" for o in result["overrides"]))
        self.assertTrue(any(o.get("target_clause") == "schedule 1" for o in result["overrides"]))
        self.assertEqual(result["human_approval_required"], True)

    def test_undated_document_and_unclear_priority(self):
        payload = {
            "documents": [
                {"document_id": "D1", "title": "Agreement", "text": "Base contract."},
                {"document_id": "D2", "title": "Side Letter A", "type": "side_letter", "date": "2026-05-01", "text": "This side letter amends clause 7."},
                {"document_id": "D3", "title": "Side Letter B", "type": "side_letter", "date": "2026-06-01", "text": "This side letter amends clause 7."},
            ]
        }
        result = build_chronology(payload)
        self.assertEqual(result["counts"]["undated"], 1)
        self.assertGreaterEqual(result["counts"]["unresolved"], 1)
        self.assertTrue(any(u["kind"] == "unclear_priority" for u in result["unresolved"]))
        self.assertEqual(result["timeline"][-1]["document_id"], "D1")
        self.assertEqual(result["timeline"][-1]["order_status"], "undated")

    def test_unknown_supersedes_and_earlier_date_conflict(self):
        payload = {
            "documents": [
                {"document_id": "D1", "title": "Contract", "date": "2026-05-01", "text": "Base."},
                {"document_id": "D2", "title": "Amendment", "type": "amendment", "date": "2026-01-01", "supersedes": ["D1", "D9"], "text": "Amends."},
            ]
        }
        result = build_chronology(payload)
        self.assertTrue(any(c["kind"] == "superseding_document_dated_earlier" for c in result["conflicts"]))
        self.assertTrue(any(u["kind"] == "unknown_supersedes_target" for u in result["unresolved"]))


if __name__ == "__main__":
    unittest.main()
