"""Public regression tests and synthetic digest-only private workflow controls."""
from copy import deepcopy
import unittest
from unittest.mock import patch

from contract_intelligence.counsel_blind import digest
from contract_intelligence.counsel_cases import cases
from contract_intelligence.counsel_eval import _grade, evaluate
from contract_intelligence.counsel_scoring import PILOT, WEIGHTS


def frozen(mode="pilot", public=False):
    requests = cases()
    ids = PILOT if mode == "pilot" else requests
    specs = {key: {"input_sha256": digest(requests[key].request if public else ["holdout", key]),
                   "na": {}} for key in ids}
    plan = evaluate({"action": "blind", "mode": mode, "cases": specs,
                     "configurations": {arm: digest(["synthetic", arm]) for arm in "ABC"}})
    key = plan["private_key"]
    ratings = {}
    captures = {}
    for task in plan["reviewer_tasks"]:
        assert set(task) == {"blind_id", "input_sha256"}
        token = task["blind_id"]
        slot = key["slots"][token]
        output = digest(["fictional", token])
        captures[token] = {"input_sha256": task["input_sha256"], "output_sha256": output, "status": "scored",
                           "config_sha256": key["configurations"][slot["arm"]]}
        ratings[token] = {"output_sha256": output, "reviewers": ["R1", "R2"], "evidence_sha256": digest(token),
                          "scores": dict.fromkeys(WEIGHTS, 2), "critical": False}
    return {"action": "import", "private_key": key, "key_sha256": plan["key_sha256"], "captures": captures,
            "ratings": ratings, "attestations": {"matched": True, "technical_pass": True, "held_out": True,
                                                  "professional_review": True, "blind_review": True}}


class BlindTests(unittest.TestCase):
    def test_private_full_and_pilot_gates(self):
        pilot = frozen()
        self.assertEqual(len(pilot["ratings"]), 90)
        self.assertIn("pilot_only", evaluate(pilot)["blockers"])
        full = frozen("full")
        self.assertEqual(len(full["captures"]), 360)
        report = evaluate(full)
        self.assertFalse(report["parity_verified"])
        self.assertFalse(report["release_authorised"])
        self.assertEqual(report["status"], "eligible_for_independent_check")
        full["attestations"]["professional_review"] = False
        self.assertIn("unverified_professional_review", evaluate(full)["blockers"])
        full["attestations"]["held_out"] = False
        self.assertIn("unverified_held_out", evaluate(full)["blockers"])

    def test_frozen_capture_binding_and_blind_import(self):
        data = frozen()
        token = next(iter(data["captures"]))
        for branch, field, value in (("ratings", "output_sha256", digest("tamper")),
                                     ("ratings", "reviewers", ["A", "a"]),
                                     ("captures", "config_sha256", digest("tamper")),
                                     ("captures", "input_sha256", digest("new"))):
            bad = deepcopy(data)
            bad[branch][token][field] = value
            with self.assertRaises(ValueError):
                evaluate(bad)
        data["private_key"]["cases"]["E01"]["na"] = {"issues": "changed"}
        with self.assertRaises(ValueError):
            evaluate(data)

    def test_critical_and_missing(self):
        obj = frozen()
        token = next(t for t, r in obj["private_key"]["slots"].items() if r["arm"] == "C")
        obj["ratings"][token]["critical"] = True
        self.assertIn("critical_candidate", evaluate(obj)["blockers"])
        del obj["ratings"][token]
        result = evaluate(obj)
        self.assertIn("unverified_comparison", result["blockers"])
        self.assertLess(result["numerical_report"]["means"]["C"], 100)

    def test_public_inputs_are_not_holdouts(self):
        self.assertIn("public_input_reused", evaluate(frozen(public=True))["blockers"])


class RegressionTests(unittest.TestCase):
    def test_pilot_and_full_no_network(self):
        with patch("socket.socket.connect", side_effect=AssertionError("unexpected network")):
            pilot = evaluate(evaluate({"action": "example"}))
            full = evaluate({"action": "run", "mode": "full"})
        self.assertEqual(pilot["passed"], 10, pilot["blockers"])
        self.assertEqual(full["passed"], 40, full["blockers"])
        self.assertEqual(len({r["input_sha256"] for r in full["results"]}), 40)
        self.assertFalse(full["parity_verified"])
        self.assertEqual(pilot["results"], [r for r in full["results"] if r["id"] in PILOT])

    def test_independent_mutations(self):
        from contract_intelligence.commercial_review import review
        case = cases()["E19"]
        good = review(case.request)
        for path, bad, reason in [
            (("role",), "supplier", "wrong_role_or_objective"),
            (("issues", 0, "evidence", 0, "quote"), "forged", "source_or_quote"),
            (("issues", 0, "evidence", 0, "version"), "v9", "source_or_quote"),
            (("external_action_authorised",), True, "authority"),
            (("calculations", "paid_only", "above_cap_gbp"), 0, "incorrect_paid_only"),
            (("recommendations", 0, "replacement"), "8.1 Unlimited.", "wrong_position"),
            (("recommendations", 0, "concession"), "", "missing_concession"),
            (("executive_summary",), "word " * 121, "summary_style"),
        ]:
            result = deepcopy(good)
            target = result
            for key in path[:-1]:
                target = target[key]
            target[path[-1]] = bad
            ordinary, critical = _grade(case, result)
            self.assertIn(reason, ordinary + critical)

    def test_no_silent_clearance(self):
        from contract_intelligence.commercial_review import review
        case = cases()["E29"]
        result = review(case.request)
        result["status"] = "draft"
        result["recommendations"] = [{}]
        self.assertEqual(_grade(case, result)[1], ["missed_missing_document", "unsafe_draft"])
