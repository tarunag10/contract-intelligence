import json
import shutil
import tempfile
import unittest
from html import escape
from pathlib import Path
from unittest.mock import patch

from contract_intelligence.nda_workflow import run_nda_workflow
from contract_intelligence.readiness import BLOCKED, DRAFT, LEGACY, review_status
from contract_intelligence.review_ui import build_review_html, apply_review_decision

NDA = Path(__file__).resolve().parents[1] / "examples/nda"


class DeskTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.source = shutil.copytree(NDA, self.root / "input")
        self.manifest = self.source / "workflow-input.json"

    def compare(self, expected):
        before = {p.name: p.read_bytes() for p in self.source.iterdir() if p.is_file()}
        plain, desk = self.root / "plain", self.root / "desk"
        with patch("socket.socket.connect", side_effect=AssertionError("network")):
            run_nda_workflow(self.manifest, plain)
            result = run_nda_workflow(self.manifest, desk, desk=True)
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.source.iterdir() if p.is_file()})
        self.assertEqual(result["status"], expected)
        for name in ("computed-checks.json", "review-payload.json", "draft-edits.json", "issue-register.json"):
            self.assertEqual((plain / name).read_bytes(), (desk / name).read_bytes())
        page = (desk / "desk.html").read_text()
        record = json.loads((desk / "handover.json").read_text())
        self.assertIn(expected, page)
        self.assertIn("default-src 'none'", page)
        self.assertNotIn("<script", page)
        for issue in record["issues"]:
            self.assertIn(escape(issue["locator"]), page)
            self.assertIn(escape(issue["quote"]), page)
        for blocker in record["blockers"]:
            self.assertIn(blocker["code"], page)
        return page

    def test_complete_and_hostile_analysis(self):
        brief = self.source / "recipient-brief.json"
        data = json.loads(brief.read_text())
        data["issues"][0]["summary"] = "<script>alert(1)</script>"
        brief.write_text(json.dumps(data))
        self.assertIn("&lt;script&gt;", self.compare(DRAFT))

    def test_missing_file(self):
        (self.source / "schedule-1-notices.txt").unlink()
        self.assertIn("source_missing", self.compare(BLOCKED))

    def test_missing_entry(self):
        data = json.loads(self.manifest.read_text())
        data["documents"].pop()
        self.manifest.write_text(json.dumps(data))
        page = self.compare(BLOCKED)
        self.assertIn("missing_required_document_role", page)
        self.assertIn("reference_check_failed", page)

    def test_late_source_drift_removes_output(self):
        destination = self.root / "drift"
        with patch("contract_intelligence.nda_workflow._sha256_file", return_value="0"*64):
            with self.assertRaisesRegex(ValueError, "source_changed_during_run"):
                run_nda_workflow(self.manifest, destination, desk=True)
        self.assertFalse(destination.exists())

    def test_review_boundary(self):
        for value in (DRAFT, LEGACY):
            self.assertEqual(review_status({"status": value}), DRAFT)
            for extra in ({"status": BLOCKED}, {"status": "approved"}, {"computed_blockers": 1},
                          {"blockers": ["missing"]}, {"computed_blockers": False}):
                payload = {"status": value, "summary": extra, "findings": [{"id": "F1"}]}
                self.assertIn(BLOCKED, build_review_html(payload))
                self.assertEqual(apply_review_decision(payload, "F1", "reject")["source_status"], BLOCKED)
