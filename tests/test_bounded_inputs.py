"""Bounded-input contract for the deterministic CLI core.

Covers the failure modes that previously escaped as raw decimal.InvalidOperation
and OverflowError tracebacks, CLI --version, workbench status validation and
spreadsheet-safe CSV export.
"""
import contextlib
import csv
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from contract_intelligence import cli
from contract_intelligence.calculations import MAX_AMOUNT, interest, liability_cap
from contract_intelligence.deadlines import add_days, limitation

ROOT = Path(__file__).resolve().parents[1]
CAL = {
    "calendar_id": "syn-ew-2027",
    "verified": True,
    "verified_on": "2026-12-20",
    "jurisdiction": "England and Wales",
    "weekend_days": [5, 6],
    "holidays": [],
}


def run_cli(*args):
    return subprocess.run(
        [sys.executable, "-m", "contract_intelligence.cli", *map(str, args)],
        cwd=ROOT, capture_output=True, text=True,
    )


class CalculationBoundTests(unittest.TestCase):
    def test_large_contract_value_is_bounded(self):
        with self.assertRaisesRegex(ValueError, "bounded limit"):
            liability_cap("1e300", "100%", 1, "aggregate")
        with self.assertRaisesRegex(ValueError, "bounded limit"):
            liability_cap("9" * 30, "500000", 1, "per-claim")
        self.assertEqual(liability_cap(str(MAX_AMOUNT), "100%", 1, "aggregate")["cap_amount"], "1000000000000000.00")

    def test_large_principal_is_bounded(self):
        with self.assertRaisesRegex(ValueError, "bounded limit"):
            interest("1e300", "5%", "2026-01-01", "2026-01-11", "simple", "actual/365")

    def test_interest_day_span_is_bounded(self):
        with self.assertRaisesRegex(ValueError, "bounded limit"):
            interest("1000", "5%", "0001-01-01", "9999-12-31", "daily", "actual/365")
        with self.assertRaisesRegex(ValueError, "bounded limit"):
            interest("1000", "5%", "1000-01-01", "3000-01-01", "simple", "actual/365")
        result = interest("1000", "5%", "2020-01-01", "2021-01-01", "daily", "actual/365")
        self.assertEqual(result["days"], 366)

    def test_existing_results_unchanged(self):
        self.assertEqual(liability_cap("0.10", "0.30", 3, "per-claim")["maximum_total_illustration"], "0.90")
        self.assertEqual(interest("1000", "8%", "2026-01-01", "2026-01-11", "simple", "actual/365")["interest_amount"], "2.19")


class DeadlineBoundTests(unittest.TestCase):
    def test_calendar_overflow_is_actionable(self):
        with self.assertRaisesRegex(ValueError, "supported calendar range"):
            add_days("9999-12-31", 100, "calendar")
        with self.assertRaisesRegex(ValueError, "supported calendar range"):
            add_days("9999-12-31", 100, "clear-days", CAL)

    def test_business_day_overflow_is_actionable(self):
        with self.assertRaisesRegex(ValueError, "supported calendar range"):
            add_days("9999-12-20", 30, "business-days", CAL)

    def test_limitation_overflow_is_actionable(self):
        with self.assertRaisesRegex(ValueError, "supported calendar range"):
            limitation("deed covenant", "9999-12-31", "deed")
        with self.assertRaisesRegex(ValueError, "supported calendar range"):
            limitation("simple debt", "9998-06-01", "simple")


class CliOverflowTests(unittest.TestCase):
    def assert_clean_error(self, result, phrase):
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertTrue(result.stderr.startswith("Error: "), result.stderr)
        self.assertIn(phrase, result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_interest_overflow_is_a_clean_error(self):
        self.assert_clean_error(
            run_cli("interest", "--principal", "1e300", "--rate", "5%", "--from", "2026-01-01", "--to", "2026-01-11",
                    "--basis", "simple", "--day-count", "actual/365"),
            "bounded limit",
        )
        self.assert_clean_error(
            run_cli("interest", "--principal", "1000", "--rate", "5%", "--from", "0001-01-01", "--to", "9999-12-31",
                    "--basis", "daily", "--day-count", "actual/365"),
            "bounded limit",
        )

    def test_liability_cap_overflow_is_a_clean_error(self):
        self.assert_clean_error(
            run_cli("liability-cap", "--contract-value", "1e300", "--cap", "100%", "--claims", "1", "--basis", "aggregate"),
            "bounded limit",
        )

    def test_deadline_overflow_is_a_clean_error(self):
        self.assert_clean_error(
            run_cli("deadline", "notice", "--trigger", "9999-12-31", "--days", "100", "--basis", "calendar"),
            "supported calendar range",
        )
        self.assert_clean_error(
            run_cli("deadline", "limitation", "--claim-type", "debt", "--date", "9999-12-31", "--instrument", "deed"),
            "supported calendar range",
        )


class CliVersionTests(unittest.TestCase):
    def test_version_flag(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            with self.assertRaises(SystemExit) as raised:
                cli.main(["--version"])
        self.assertEqual(raised.exception.code, 0)
        text = out.getvalue()
        self.assertIn("contract-intel", text)
        self.assertRegex(text, r"\d+\.\d+\.\d+")

    def test_version_flag_on_module_entrypoint(self):
        result = subprocess.run([sys.executable, "-m", "contract_intelligence", "--version"], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("contract-intel", result.stdout)


class WorkbenchStatusCliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.matter = base / "matter.json"
        self.record = base / "wb.json"
        request = {
            "matter_id": "SYN-wb", "scope": "risk", "jurisdiction": "England and Wales",
            "as_of": "2026-12-20", "synthetic": True, "task": "Review",
            "documents": [{"document_id": "D1", "state": "available", "text": "Liability is capped at GBP 100,000."}],
        }
        self.matter.write_text(json.dumps(request), encoding="utf-8")
        created = run_cli("workbench", "init", self.matter, self.record)
        self.assertEqual(created.returncode, 0, created.stderr)
        added = run_cli("workbench", "add-issue", self.record, "--key", "risk.liability_cap", "--document-id", "D1",
                        "--locator", "document", "--risk", "R2", "--summary", "Cap wording needs review.")
        self.assertEqual(added.returncode, 0, added.stderr)

    def tearDown(self):
        self.tmp.cleanup()

    def test_requires_exactly_one_target(self):
        missing = run_cli("workbench", "set-status", self.record, "--status", "open")
        self.assertEqual(missing.returncode, 2)
        self.assertIn("exactly one of --issue or --document-id", missing.stderr)
        both = run_cli("workbench", "set-status", self.record, "--issue", "ISS-001", "--document-id", "D1", "--status", "open")
        self.assertEqual(both.returncode, 2)
        self.assertIn("exactly one of --issue or --document-id", both.stderr)

    def test_status_family_is_validated_per_target(self):
        bad_issue = run_cli("workbench", "set-status", self.record, "--issue", "ISS-001", "--status", "signed")
        self.assertEqual(bad_issue.returncode, 2)
        self.assertIn("issue status", bad_issue.stderr)
        bad_document = run_cli("workbench", "set-status", self.record, "--document-id", "D1", "--status", "closed")
        self.assertEqual(bad_document.returncode, 2)
        self.assertIn("lifecycle status", bad_document.stderr)

    def test_valid_updates_still_work(self):
        issue = run_cli("workbench", "set-status", self.record, "--issue", "ISS-001", "--status", "proposed", "--note", "draft")
        self.assertEqual(issue.returncode, 0, issue.stderr)
        self.assertEqual(json.loads(issue.stdout)["status"], "proposed")
        document = run_cli("workbench", "set-status", self.record, "--document-id", "D1", "--status", "received")
        self.assertEqual(document.returncode, 0, document.stderr)
        self.assertEqual(json.loads(document.stdout)["documents"][0]["lifecycle_status"], "received")


class ExportActionsCsvTests(unittest.TestCase):
    def test_formula_cells_are_neutralised(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            workflow = base / "wf.json"
            output = base / "actions.csv"
            workflow.write_text(json.dumps({"actions": [
                {"key": "a1", "action": "=HYPERLINK(\"http://example.invalid\")", "owner": "+1", "deadline": None},
                {"key": "a2", "action": "Review cap", "owner": "Counsel", "deadline": "2027-01-06"},
            ]}), encoding="utf-8")
            result = run_cli("export-actions", workflow, output)
            self.assertEqual(result.returncode, 0, result.stderr)
            rows = list(csv.reader(io.StringIO(output.read_text(encoding="utf-8"))))
            self.assertEqual(rows[0], ["key", "action", "owner", "deadline", "source_role"])
            self.assertEqual(rows[1][1], "'=HYPERLINK(\"http://example.invalid\")")
            self.assertEqual(rows[1][2], "'+1")
            self.assertEqual(rows[2][1], "Review cap")
            self.assertEqual(rows[2][2], "Counsel")
            self.assertIn("apostrophe", result.stdout)


if __name__ == "__main__":
    unittest.main()
