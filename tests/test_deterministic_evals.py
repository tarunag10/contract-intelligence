"""Deterministic golden evaluation suite for the offline Python core."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from contract_intelligence.deterministic_eval import (
    DEFAULT_CASES,
    TOOLS,
    load_cases,
    main,
    run_cases,
    validate_suite,
)

ROOT = Path(__file__).resolve().parents[1]


class DeterministicSuiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.suite = load_cases()

    def test_shipped_suite_passes(self):
        report = run_cases(self.suite)
        self.assertEqual(report["status"], "passed", report["failures"])
        self.assertEqual(report["failed"], 0)
        self.assertEqual(report["case_count"], report["passed"])
        self.assertGreaterEqual(report["case_count"], 12)
        self.assertTrue(DEFAULT_CASES.is_file())
        self.assertIn("not legal advice", report["note"])

    def test_suite_covers_calculations_dates_and_review(self):
        tools = {case["tool"] for case in self.suite["cases"]}
        self.assertEqual(tools, set(TOOLS))
        self.assertTrue(any("expect_error" in case for case in self.suite["cases"]))

    def test_mismatch_is_reported_and_fails(self):
        suite = copy.deepcopy(self.suite)
        case = next(item for item in suite["cases"] if item["tool"] == "liability_cap" and "expect" in item)
        case["expect"]["maximum_total_illustration"] = "1.00"
        report = run_cases(suite)
        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["failed"], 1)
        self.assertEqual(report["failures"][0]["case_id"], case["case_id"])
        self.assertTrue(any("maximum_total_illustration" in problem for problem in report["failures"][0]["problems"]))

    def test_error_expectation_must_match(self):
        suite = copy.deepcopy(self.suite)
        case = next(item for item in suite["cases"] if "expect_error" in item)
        case["expect_error"] = "a phrase that is not raised"
        report = run_cases(suite)
        self.assertEqual(report["status"], "failed")
        self.assertIn(case["case_id"], {failure["case_id"] for failure in report["failures"]})

    def test_missing_finding_is_reported(self):
        suite = copy.deepcopy(self.suite)
        case = next(item for item in suite["cases"] if "expect_findings" in item)
        case["expect_findings"] = [{"key": "risk.indemnity", "status": "missing"}]
        report = run_cases(suite)
        self.assertEqual(report["status"], "failed")
        self.assertTrue(any("finding not found" in problem for problem in report["failures"][0]["problems"]))

    def test_suite_validation_errors(self):
        bad = copy.deepcopy(self.suite)
        bad["cases"][0]["tool"] = "unknown-tool"
        with self.assertRaisesRegex(ValueError, "unknown tool"):
            validate_suite(bad)
        bad = copy.deepcopy(self.suite)
        bad["cases"][1]["case_id"] = bad["cases"][0]["case_id"]
        with self.assertRaisesRegex(ValueError, "duplicate case_id"):
            validate_suite(bad)
        bad = copy.deepcopy(self.suite)
        bad["cases"][0].pop("expect")
        with self.assertRaisesRegex(ValueError, "exactly one of expect or expect_error"):
            validate_suite(bad)
        bad = copy.deepcopy(self.suite)
        target = next(case for case in bad["cases"] if case["tool"] == "liability_cap")
        target["arguments"] = {"contract_value": "1"}
        with self.assertRaisesRegex(ValueError, "missing arguments"):
            validate_suite(bad)
        bad = copy.deepcopy(self.suite)
        target = next(case for case in bad["cases"] if case["tool"] == "liability_cap")
        target["arguments"]["unexpected"] = 1
        with self.assertRaisesRegex(ValueError, "unknown arguments"):
            validate_suite(bad)


class DeterministicCliTests(unittest.TestCase):
    def test_cli_reports_passed(self):
        result = subprocess.run([sys.executable, "-m", "contract_intelligence", "deterministic-eval"],
                                cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["status"], "passed")

    def test_module_entrypoint_and_bad_file(self):
        self.assertEqual(main([]), 0)
        with tempfile.TemporaryDirectory() as tmp:
            broken = Path(tmp) / "cases.json"
            broken.write_text("{not json", encoding="utf-8")
            self.assertEqual(main([str(broken)]), 2)
            failed = Path(tmp) / "failed.json"
            suite = json.loads(DEFAULT_CASES.read_text(encoding="utf-8"))
            suite["cases"] = [case for case in suite["cases"] if case["case_id"] == "DET-CAP-01"]
            suite["cases"][0]["expect"]["maximum_total_illustration"] = "1.00"
            failed.write_text(json.dumps(suite), encoding="utf-8")
            self.assertEqual(main([str(failed)]), 1)


if __name__ == "__main__":
    unittest.main()
