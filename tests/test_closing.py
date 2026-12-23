from copy import deepcopy
import unittest
from unittest.mock import patch

from contract_intelligence.closing import check


class ClosingTests(unittest.TestCase):
    def setUp(self):
        self.request = check({"action": "example"})
        self.bank, self.insurance, self.plan = self.request["conditions"]

    def test_example_records_only(self):
        initial = deepcopy(self.request)
        with patch("socket.socket.connect", side_effect=AssertionError("network")):
            result = check(self.request)
        self.assertEqual(initial, self.request)
        self.assertEqual(result["blockers"], ["insurance: event_overdue"])
        self.assertEqual([r["state"] for r in result["rows"]], ["satisfied_reported", "overdue", "waived_reported"])
        citation = result["rows"][2]["citations"]["authority"]
        self.assertEqual(self.request["documents"][1]["text"][citation["start"]:citation["end"]], citation["quote"])

    def test_documented_condition_order_and_no_authorisation(self):
        self.request["conditions"] = [self.plan, self.bank]
        result = check(self.request)
        self.assertEqual(result["status"], "ok")
        self.assertFalse(result["external_action_authorised"])
        self.assertTrue(result["human_approval_required"])
        self.bank["event"] = None
        self.assertIn("plan: unresolved_dependency:bank", check(self.request)["blockers"])

    def test_date_boundaries(self):
        self.request["as_of"] = "2027-03-02"
        self.assertIn("insurance: event_pending", check(self.request)["blockers"])
        self.request["as_of"] = "2027-03-01"
        self.assertIn("plan: future_event", check(self.request)["blockers"])
        self.bank["due"] = "2027-02-28"
        self.assertIn("bank: late_event", check(self.request)["blockers"])
        self.plan["event"]["date"] = "2027-03-01"
        self.bank["due"] = None
        reasons = check(self.request)["blockers"]
        self.assertIn("plan: event_date_not_unique_or_missing", reasons)
        self.assertIn("plan: dependency_order_unproven:bank", reasons)

    def test_waiver_requires_distinct_earlier_delegation(self):
        self.plan["waivable"] = False
        self.plan["event"]["authority"] = deepcopy(self.plan["event"])
        del self.plan["event"]["authority"]["kind"]
        del self.plan["event"]["authority"]["authority"]
        reasons = check(self.request)["blockers"]
        for issue in ("waiver_not_permitted", "authority_overlapping_evidence", "authority_not_established_before_event"):
            self.assertIn("plan: " + issue, reasons)
        self.plan["event"]["authority"] = None
        self.assertIn("plan: waiver_authority_missing", check(self.request)["blockers"])

    def test_missing_wrong_and_ambiguous_citations(self):
        self.bank["source"]["version"] = "v1"
        self.plan["event"]["evidence"]["quote"] = "Unrelated"
        self.request["documents"][1]["text"] += self.bank["event"]["evidence"]["quote"]
        reasons = check(self.request)["blockers"]
        self.assertIn("bank: source_wrong_version", reasons)
        self.assertIn("plan: event_missing_quote", reasons)
        self.assertIn("bank: event_ambiguous_quote", reasons)
        self.request["documents"] = []
        self.assertIn("bank: source_missing_document", check(self.request)["blockers"])

    def test_empty_missing_dependency_and_cycles(self):
        self.assertIn("no_conditions", check(dict(self.request, conditions=[]))["blockers"])
        self.plan["depends_on"] = ["absent"]
        self.assertIn("plan: unresolved_dependency:absent", check(self.request)["blockers"])
        self.plan["depends_on"] = ["bank"]
        self.bank["depends_on"] = ["plan"]
        self.assertTrue(all(r["state"] == "blocked" for r in check(self.request)["rows"]))

    def test_reject_conflicting_or_malformed_inputs(self):
        for bad in ({"documents": self.request["documents"] * 2}, {"conditions": [self.bank] * 2},
                    {"as_of": "2027-02-29"}, {"authorised": True}, {"action": "sign"}):
            with self.assertRaises(ValueError):
                check(dict(self.request, **bad))
