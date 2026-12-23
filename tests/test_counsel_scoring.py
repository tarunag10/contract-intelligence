"""Mechanical checks with synthetic adjudications, never live model results."""
import hashlib
import json
import unittest
from copy import deepcopy

from contract_intelligence.counsel_scoring import PILOT, WEIGHTS, score_benchmark, score_dimensions


def fixture(mode="full"):
    ids = PILOT if mode == "pilot" else [f"E{i:02}" for i in range(1, 41)]
    cases = {}
    runs = []
    for case in ids:
        digest = hashlib.sha256(case.encode()).hexdigest()
        cases[case] = {"input_sha256": digest, "na": {}}
        for arm in "ABC":
            for repeat in range(1, 4):
                runs.append({"case": case, "arm": arm, "repeat": repeat, "input_sha256": digest,
                             "status": "scored", "scores": dict.fromkeys(WEIGHTS, 2),
                             "critical": False, "evidence_id": f"{case}-{arm}-{repeat}"})
    return {"version": 2, "mode": mode, "cases": cases, "runs": runs, "matched": True, "technical_pass": True}


class ScoringTests(unittest.TestCase):
    def test_normalisation(self):
        scores = dict.fromkeys(WEIGHTS, 2)
        scores["correctness"] = 1
        self.assertEqual(score_dimensions(scores, {}), 90)
        na = {key: "predeclared" for key in WEIGHTS if key not in ("correctness", "negotiation")}
        self.assertAlmostEqual(score_dimensions({"correctness": 2, "negotiation": 1}, na), 83.333333, places=5)

    def test_reject_invalid_ratings(self):
        for value in (3, -1, 1.0, True, None, "N/A"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                score_dimensions(dict.fromkeys(WEIGHTS, value), {})
        for scores, na in [({}, {}), ({}, dict.fromkeys(WEIGHTS, "reason")),
                           ({"extra": 1}, {}), (dict.fromkeys(WEIGHTS, 1), {"correctness": "overlap"}),
                           (dict.fromkeys(WEIGHTS, 1), {"unknown": "bad"})]:
            with self.assertRaises(ValueError):
                score_dimensions(scores, na)

    def test_complete_order_independent(self):
        data = fixture()
        report = score_benchmark(data)
        self.assertTrue(report["passed"])
        self.assertEqual(report["bootstrap"]["clusters"], 37)
        self.assertEqual(report["means"]["C"], 100)
        data["runs"].reverse()
        self.assertEqual(report, score_benchmark(data))
        json.dumps(report, allow_nan=False)

    def test_partial_and_timeout_count_zero_without_raising_comparison(self):
        data = fixture()
        data["runs"].pop()
        missing = score_benchmark(data)
        self.assertAlmostEqual(missing["means"]["C"], 100 * 119 / 120, places=4)
        self.assertFalse(missing["passed"])
        self.assertIsNone(missing["paired_delta"])
        row = data["runs"][0]
        row["status"] = "timeout"
        del row["scores"]
        self.assertEqual(score_benchmark(data)["failed"], ["E01-A-1"])

    def test_gates(self):
        for field in ("matched", "technical_pass"):
            data = fixture()
            data[field] = False
            self.assertFalse(score_benchmark(data)["passed"])
        self.assertFalse(score_benchmark(fixture("pilot"))["passed"])
        data = fixture()
        data["runs"][-1]["critical"] = True
        report = score_benchmark(data)
        self.assertFalse(report["passed"])
        self.assertEqual(report["critical_candidate"], ["E40-C-3"])
        data = fixture()
        for row in data["runs"]:
            row["scores"]["drafting"] = 0
        self.assertIn("below_90", score_benchmark(data)["blockers"])

    def test_paired_uncertainty_and_regression(self):
        data = fixture()
        data["runs"][-1]["scores"]["communication"] = 0
        self.assertIn("reference_deficit", score_benchmark(data)["blockers"])
        data["runs"][0]["scores"]["communication"] = 0
        report = score_benchmark(data)
        self.assertEqual(report["paired_delta"], 0)
        self.assertIn("inconclusive_interval", report["blockers"])

    def test_strict_structure(self):
        data = fixture("pilot")
        for key, value in [("repeat", True), ("repeat", 4), ("case", "E02"), ("arm", "X"),
                           ("evidence_id", ""), ("critical", 0), ("input_sha256", "a"*64),
                           ("status", "skipped"), ("extra", 1)]:
            altered = deepcopy(data)
            altered["runs"][0][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                score_benchmark(altered)
        data["runs"][1] = data["runs"][0]
        with self.assertRaises(ValueError):
            score_benchmark(data)
        data["cases"].pop("E01")
        with self.assertRaises(ValueError):
            score_benchmark(data)
