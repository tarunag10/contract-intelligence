"""Offline monitoring of explicitly pinned synthetic legal source records."""
from copy import deepcopy
import json
import unittest
from unittest.mock import patch

from contract_intelligence.source_monitor import watch
from contract_intelligence.source_review import review


class SourceMonitorTests(unittest.TestCase):
    def setUp(self):
        self.batch = watch({"action": "example"})
        self.key = "england-wales"
        self.entry = self.batch["records"][self.key]
        self.pin = self.batch["pins"][self.key]

    def row(self):
        report = watch(self.batch)
        self.assertEqual(report["status"], "blocked")
        self.assertTrue(report["blockers"])
        self.assertFalse(report["current_law_verified"])
        self.assertIn("COM-01", report["impact"]["candidate_forms"])
        return next(r for r in report["rows"] if r["id"] == self.key)

    def test_quiet_no_network_or_updates(self):
        original = deepcopy(self.batch)
        with patch("socket.socket.connect", side_effect=AssertionError("network")):
            report = watch(self.batch)
        self.assertEqual(report["status"], "unchanged")
        self.assertEqual(self.batch, original)
        self.assertEqual(report["blockers"], [])
        self.assertEqual(len(report["rows"]), 2)
        self.assertEqual(report["impact"]["candidate_forms"], [])
        self.assertFalse(report["external_action_authorised"])
        self.assertFalse(report["automatic_updates"])
        self.assertNotIn("Synthetic exercise only", json.dumps(report))

    def test_missing_and_invalid_sibling_survives(self):
        del self.batch["records"][self.key]
        self.assertIn("missing_record", self.row()["blockers"])
        self.batch["records"][self.key] = {"action": "example"}
        self.assertIn("invalid_record", self.row()["blockers"])
        self.batch["records"][self.key] = self.entry
        self.entry["review"]["approved"] = True
        self.assertIn("invalid_record", self.row()["blockers"])
        self.assertEqual(watch(self.batch)["rows"][1]["status"], "unchanged")

    def test_as_of_cannot_be_backdated_by_record(self):
        self.batch["as_of"] = "2028-01-01"
        alerts = self.row()["blockers"]
        self.assertIn("stale_review", alerts)
        self.assertIn("expired_source", alerts)
        self.assertNotIn("source_changed", alerts)
        self.assertEqual(len(watch(self.batch)["impact"]["candidate_clauses"]), 1)

    def test_pinned_candidate_even_after_declared_review(self):
        prior = deepcopy(self.entry["source"])
        self.entry["source"].update(version="v2", supersedes_sha256=self.pin["source_sha256"],
                                    extract=prior["extract"] + " Changes apply in the new example.")
        self.entry["previous"] = prior
        self.entry["review"]["fingerprint"] = review(self.entry)["fingerprint"]
        result = self.row()
        self.assertEqual(result["event"], "substantive_candidate")
        self.assertIn("source_changed", result["blockers"])
        self.assertIn("review_changed", result["blockers"])
        self.assertNotIn("predecessor_not_pinned", result["blockers"])
        self.entry["previous"]["version"] = "unexpected"
        self.assertIn("predecessor_not_pinned", self.row()["blockers"])

    def test_status_only_and_review_only(self):
        self.entry["review"]["reviewer"] = "Another reviewer"
        self.assertIn("review_changed", self.row()["blockers"])
        self.assertNotIn("source_changed", self.row()["blockers"])
        for status in ("withdrawn", "unavailable", "superseded"):
            self.entry["source"]["status"] = status
            self.assertIn("source_" + status, self.row()["blockers"])

    def test_bad_pins_and_record_identity(self):
        self.entry["id"] = "singapore"
        self.assertIn("module_mismatch", self.row()["blockers"])
        del self.batch["pins"][self.key]
        self.assertIn("missing_pin", self.row()["blockers"])
        self.batch["pins"][self.key] = {"source_sha256": "x"}
        self.assertIn("invalid_pin", self.row()["blockers"])

    def test_strict_manifest(self):
        for bad in (None, {}, dict(self.batch, expected=[]), dict(self.batch, expected=["missing"]),
                    dict(self.batch, expected=self.batch["expected"] * 2), dict(self.batch, allow_network=True),
                    dict(self.batch, expected=[self.key]), dict(self.batch, as_of="2027-02-29")):
            with self.assertRaises(ValueError):
                watch(bad)
