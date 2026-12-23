"""Fictional date calculations only. No external reminder or dispatch."""
import unittest
from copy import deepcopy
from unittest.mock import patch

from contract_intelligence.obligations import calculate


class CalendarTests(unittest.TestCase):
    def setUp(self):
        self.data = calculate({"action": "example"})
        self.first = self.data["obligations"][0]

    def row(self, n=0):
        return calculate(self.data)["rows"][n]

    def test_offline_calendar_round_trip(self):
        original = deepcopy(self.data)
        with patch("socket.socket.connect", side_effect=AssertionError("network")):
            result = calculate(self.data)
        self.assertEqual(result["blockers"], [])
        self.assertEqual(self.data, original)
        self.assertFalse(result["external_action_authorised"])
        self.assertEqual(self.row()["renewal_date"], "2028-02-29")
        self.assertEqual(self.row()["due_date"], "2028-01-30")
        self.assertEqual(self.row()["reminder_date"], "2028-01-23")
        self.assertEqual(self.row(1)["due_date"], "2028-02-01")
        self.assertEqual(self.row(2)["state"], "completion_recorded")

    def test_month_end_and_anniversary(self):
        self.first["offset"] = 2
        self.assertEqual(self.row()["renewal_date"], "2028-03-31")
        self.first["offset"] = 1
        self.first["trigger"] = "2028-02-29"
        self.data["documents"][0]["text"] = self.data["documents"][0]["text"].replace("2028-01-31", "2028-02-29")
        self.first["source"]["quote"] = self.first["source"]["quote"].replace("2028-01-31", "2028-02-29")
        self.assertEqual(self.row()["renewal_date"], "2028-03-31")
        self.first["month_rule"] = "clip"
        self.assertEqual(self.row()["renewal_date"], "2028-03-29")
        self.first["offset"] = 12
        self.assertEqual(self.row()["renewal_date"], "2029-02-28")

    def test_calendar_explicit_holidays_and_coverage(self):
        item = self.data["obligations"][1]
        calendar = item["calendar"]
        calendar["holidays"] = []
        self.assertEqual(self.row(1)["due_date"], "2028-01-31")
        calendar["valid_to"] = "2028-01-30"
        self.assertEqual(self.row(1)["state"], "blocked")
        calendar["valid_to"] = "2028-12-31"
        calendar["weekend_days"] = list(range(7))
        self.assertIsNone(self.row(1)["due_date"])
        del item["calendar"]
        self.assertTrue(self.row(1)["blockers"])

    def test_manual_reminder_boundaries(self):
        for value, expected in (("2028-01-22", "upcoming"), ("2028-01-23", "reminder_due"),
                                ("2028-01-30", "due_today"), ("2028-01-31", "overdue")):
            self.data["as_of"] = value
            self.assertEqual(self.row()["state"], expected)

    def test_missing_evidence_and_wrong_version(self):
        self.first["source"]["version"] = "draft"
        self.assertIsNone(self.row()["due_date"])
        self.first["source"]["version"] = self.data["documents"][0]["version"]
        self.data["documents"][0]["text"] += self.first["source"]["quote"]
        self.assertIn("ambiguous", str(self.row()["blockers"]))
        self.first["source"]["quote"] = "invented"
        self.assertTrue(self.row()["blockers"])

    def test_blank_and_invalid_inputs(self):
        for field in ("owner", "trigger", "execution_source", "source", "offset", "month_rule"):
            old = self.first.pop(field)
            self.assertEqual(self.row()["state"], "blocked")
            self.first[field] = old
        self.first["offset"] = True
        self.assertTrue(self.row()["blockers"])
        self.first["offset"] = 1
        self.first["trigger"] = "2027-02-29"
        self.assertTrue(self.row()["blockers"])

    def test_completion_is_not_inferred_from_presence(self):
        item = self.data["obligations"][2]
        item["completion"]["date"] = "2030-01-01"
        self.assertEqual(self.row(2)["state"], "blocked")
        item["completion"]["source"]["quote"] = "missing"
        self.assertEqual(self.row(2)["state"], "blocked")
        del item["completion"]
        self.assertNotEqual(self.row(2)["state"], "completion_recorded")

    def test_strict_request(self):
        for bad in (dict(self.data, send=True), dict(self.data, obligations=[]),
                    dict(self.data, documents=self.data["documents"] * 2),
                    dict(self.data, obligations=self.data["obligations"] * 2)):
            with self.assertRaises(ValueError):
                calculate(bad)

    def test_bad_calendar_facts_and_unverified_status(self):
        item = self.data["obligations"][1]
        for change in ({"verified": False}, {"verified_on": "2030-01-01"}, {"weekend_days": [0, 0]},
                       {"holidays": ["2028-01-31", "2028-01-31"]}, {"holidays": ["2028-02-31"]}):
            original = item["calendar"]
            item["calendar"] = dict(original, **change)
            self.assertIsNone(self.row(1)["due_date"])
            item["calendar"] = original

    def test_excerpt_reuse_and_trigger_mismatch(self):
        self.first["trigger"] = "2028-01-30"
        self.assertIn("Trigger", str(self.row()["blockers"]))
        self.first["execution_source"] = dict(self.first["source"], quote="Notice requires 30 calendar days.")
        self.assertIn("execution", str(self.row()["blockers"]))
        item = self.data["obligations"][2]
        self.data["documents"][1]["text"] = "Certificate supplied on 2027-12-20"
        item["completion"]["source"]["quote"] = self.data["documents"][1]["text"]
        item["completion"]["date"] = "2027-12-20"
        self.assertEqual(self.row(2)["state"], "blocked")
