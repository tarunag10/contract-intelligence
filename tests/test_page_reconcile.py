import unittest
from unittest.mock import patch

from contract_intelligence.page_reconcile import reconcile


class PageChecks(unittest.TestCase):
    def setUp(self):
        self.example = reconcile({"action": "example"})
        self.one = dict(self.example, page_count=1, native=self.example["native"][:1], ocr=self.example["ocr"][:1])

    def test_conflicting_numbers_currency_and_negation(self):
        with patch("socket.socket.connect", side_effect=AssertionError):
            result = reconcile(self.example)
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["pages"][0]["issues"], [])
        self.assertEqual(set(result["pages"][1]["issues"]),
                         {"text_mismatch", "currency_mismatch", "number_mismatch", "negation_mismatch"})
        self.assertEqual(result["pages"][2]["issues"], ["missing_native", "low_confidence"])
        self.assertIn("Sample-MSA-v1, p.2: negation_mismatch", result["blockers"])
        self.assertIsNone(result["authoritative_text"])
        self.assertNotIn("Fees shall", str(result))

    def test_confidence_boundaries(self):
        for score, ok in [(None, False), (0, False), (89.99, False), (90, True), (100, True)]:
            self.one["ocr"][0]["confidence"] = score
            result = reconcile(self.one)
            self.assertEqual(result["status"] == "ok", ok)
            self.assertTrue(result["human_approval_required"])
            self.assertFalse(result["external_action_authorised"])
            self.assertIsNone(result["authoritative_text"])

    def test_empty_duplicate_and_missing(self):
        result = reconcile(dict(self.one, native=[], ocr=[]))
        self.assertEqual(result["pages"][0]["issues"], ["missing_native", "missing_ocr"])
        self.one["native"][0]["text"] = " "
        self.assertIn("unreadable_native", reconcile(self.one)["pages"][0]["issues"])
        for override in ({"native": self.one["native"] * 2}, {"source_sha256": "bad"},
                         {"page_count": True}, {"page_count": 501}, {"document_id": "../test"},
                         {"native": [{"page": 2, "text": "unknown"}]}):
            with self.assertRaises(ValueError):
                reconcile(dict(self.one, **override))

    def test_whitespace_and_moved_negation(self):
        self.one["ocr"][0]["text"] = "1. Scope\nof  services."
        report = reconcile(self.one)["pages"][0]
        self.assertFalse(report["issues"])
        self.assertNotEqual(report["native_sha256"], report["ocr_sha256"])
        self.one["native"][0]["text"] = "A shall not pay. B shall pay."
        self.one["ocr"][0]["text"] = "A shall pay. B shall not pay."
        self.assertIn("text_mismatch", reconcile(self.one)["pages"][0]["issues"])

    def test_invalid_scores(self):
        for value in (True, -1, 101, "90", float("nan"), float("inf")):
            self.one["ocr"][0]["confidence"] = value
            with self.assertRaises(ValueError):
                reconcile(self.one)
