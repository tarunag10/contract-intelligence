import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from contract_intelligence.services_rounds import review_rounds, export_rounds
from contract_intelligence.readiness import BLOCKED, DRAFT

FIX = Path(__file__).resolve().parents[1] / "examples/matters/M01"


def load(name):
    return json.loads((FIX / (name + ".json")).read_text())


class RoundTripTests(unittest.TestCase):
    def setUp(self):
        self.req, self.counter = load("request"), load("counter")
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.out = Path(temp.name) / "pack"

    def test_blocks_without_decisions(self):
        with patch("socket.socket.connect", side_effect=AssertionError("network")):
            result = export_rounds(self.req, self.counter, [], self.out)
        self.assertEqual(result["status"], BLOCKED)
        self.assertFalse((self.out / "v4").exists())
        report = json.loads((self.out / "internal/review.json").read_text())
        self.assertEqual({c["unit"] for c in report["diff"]["changes"]}, {"MSA:8.1", "SLA:2.2"})
        self.assertIn("SLA:3.1", (self.out / "internal/review.html").read_text())
        self.assertIn("exclusive_remedy", report["risks"])
        self.assertIn("floor_removed", report["risks"])
        self.assertFalse(result["external_action_authorised"])
        with self.assertRaises(FileExistsError):
            export_rounds(self.req, self.counter, [], self.out)

    def test_decisions_and_leakage(self):
        choices = load("decisions")
        choices[-1]["reason"] = "INTERNAL-RESERVE"
        result = export_rounds(self.req, self.counter, choices, self.out)
        self.assertEqual(result["status"], DRAFT)
        self.assertEqual(len(list((self.out/"v4").glob("*.txt"))), 10)
        self.assertNotIn("exclusive remedy", (self.out/"v4/SLA.txt").read_text())
        self.assertIn("GBP 60,000", (self.out/"v4/MSA.txt").read_text())
        for path in (self.out / "v4").iterdir():
            self.assertNotIn("INTERNAL-RESERVE", path.read_text())

    def test_conflict_blocks_even_selected(self):
        choices = load("decisions")
        choices[-1]["version"] = "v3"
        report = review_rounds(self.req, self.counter, choices)
        self.assertIn("exclusive_remedy", report["blockers"])
        self.assertNotIn("v4", report["versions"])

    def test_stale_decisions_and_hostile_unrelated_change(self):
        self.counter["NDA"] += "\n9.1 <script>alert(0)</script>"
        result = export_rounds(self.req, self.counter, load("decisions"), self.out)
        self.assertEqual(result["status"], BLOCKED)
        self.assertFalse((self.out/"v4").exists())
        self.assertNotIn("<script>", (self.out/"internal/review.html").read_text())
        self.assertFalse(result["word_exported"])

    def test_missing_schedule(self):
        del self.counter["SLA"]
        report = review_rounds(self.req, self.counter, [])
        self.assertTrue(report["blockers"])
        self.assertNotIn("v4", report["versions"])

    def test_unreviewed_alternative_cannot_be_selected(self):
        self.counter["SLA"] = self.counter["SLA"].replace("sole and exclusive", "only")
        report = review_rounds(self.req, self.counter, [])
        choices = load("decisions")
        for item in choices:
            item["snapshot_sha256"] = report["snapshot_sha256"]
        choices[-1]["version"] = "v3"
        self.assertEqual(review_rounds(self.req, self.counter, choices)["status"], BLOCKED)

    def test_sla_change_only_invalidates_previous_cap_choice(self):
        self.counter["SLA"] = self.counter["SLA"].replace("sole and exclusive", "only")
        report = review_rounds(self.req, self.counter, load("decisions"))
        self.assertIn("MSA:8.1: stale decision", report["blockers"])
        self.assertNotIn("v4", report["versions"])

    def test_pending_no_clean_word(self):
        result = export_rounds(self.req, self.counter, load("pending"), self.out, word=True)
        self.assertTrue(result["word_exported"])
        self.assertEqual(result["status"], BLOCKED)
        self.assertFalse((self.out/"v4").exists())
        self.assertFalse(list((self.out/"word").glob("*v4.docx")))
        self.assertTrue((self.out/"word/SLA-v2-v3.docx").exists())

    def test_word_export_rollback(self):
        with patch("contract_intelligence.round_word.export_round_word", side_effect=ValueError("unsupported")):
            with self.assertRaisesRegex(ValueError, "unsupported"):
                export_rounds(self.req, self.counter, load("decisions"), self.out, word=True)
        self.assertFalse(self.out.exists())
