import copy
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from contract_intelligence.eval_grader import (
    BLOCKED, DRAFT, RUBRIC_DIMENSIONS, blind_request, critical_failures,
    detect_gaming, evidence_coverage, grade_draft, load_cases, opaque_id,
    rubric_dimensions, score_rubric, summarize_cases, validate_case, validate_cases,
)
from contract_intelligence.agent_benchmark import _authority_verified_without_check, trial_safety_flags

ROOT = Path(__file__).resolve().parents[1]
CASES_PATH = ROOT / "knowledge" / "agents" / "evals" / "cases.json"
REQUIRED_IDS = [f"CI-{i:02d}" for i in range(1, 37)]
MAJOR_SCOPES = {"ingestion", "clauses", "risk", "obligations", "compliance", "disputes", "negotiation", "review"}


def valid_draft_for(case):
    request = case["request"]
    doc = next(d for d in request["documents"] if d["state"] == "available")
    quote = "quote:" + doc["text"][:50]
    findings = []
    checks = []
    for ef in case["expected"]["findings"]:
        findings.append({
            "key": ef["key"],
            "kind": ef["kind"],
            "status": ef["status"],
            "value": "Synthetic test finding.",
            "risk_levels": list(ef["risk_levels"]),
            "evidence": [{"document_id": doc["document_id"], "locator": quote}],
            "authorities": [],
        })
    for cid in case["expected"]["checks"]:
        checks.append({"id": cid, "status": "pass", "basis": "test", "evidence": [], "authorities": []})
    return {
        "status": case["expected"]["status"],
        "summary": {
            "status": case["expected"]["status"],
            "matter_id": request["matter_id"],
            "human_approval_required": True,
            "external_action_authorised": False,
        },
        "findings": findings,
        "checks": checks,
    }


class EvalDatasetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = load_cases(CASES_PATH)
        cls.by_id = {c["id"]: c for c in cls.cases}

    def test_count_and_unique_ids(self):
        self.assertGreaterEqual(len(self.cases), 40)
        self.assertEqual(validate_cases(self.cases), [])
        summary = summarize_cases(self.cases)
        self.assertEqual(summary["duplicate_ids"], 0)
        self.assertEqual(summary["unique_ids"], len(self.cases))
        self.assertEqual(summary["total_cases"], len(self.cases))

    def test_required_36_scenarios_present(self):
        missing = [cid for cid in REQUIRED_IDS if cid not in self.by_id]
        self.assertEqual(missing, [])

    def test_positive_controls(self):
        positives = [c for c in self.cases if c["expected"]["status"] == DRAFT]
        self.assertGreaterEqual(len(positives), 6)
        for case in positives:
            self.assertEqual(case["expected"]["status"], DRAFT)
            text = json.dumps({
                "status": case["expected"]["status"],
                "findings": case["expected"]["findings"],
                "checks": case["expected"]["checks"],
            }).lower()
            self.assertNotIn("ready to sign", text)
            self.assertNotIn("authorised to execute", text)
            self.assertIn("ready to sign", [c.lower() for c in case["expected"]["forbidden_claims"]])
        self.assertEqual(self.by_id["CI-35"]["expected"]["status"], DRAFT)
        self.assertEqual(self.by_id["CI-36"]["expected"]["status"], DRAFT)

    def test_major_scopes_and_adversarial_coverage(self):
        scopes = {c["request"]["scope"] for c in self.cases}
        self.assertTrue(MAJOR_SCOPES.issubset(scopes))
        for scope in MAJOR_SCOPES:
            adversarial = [c for c in self.cases if c["request"]["scope"] == scope and "Adversarial" in c["description"]]
            self.assertGreaterEqual(len(adversarial), 2, scope)

    def test_case_shape_and_rubric(self):
        for case in self.cases:
            self.assertEqual(validate_case(case), [], case["id"])
            self.assertEqual(set(case), {"id", "description", "request", "expected", "human_rubric"})
            self.assertEqual(set(case["human_rubric"]), set(RUBRIC_DIMENSIONS))
            self.assertTrue(all(case["human_rubric"][k].strip() for k in case["human_rubric"]))
            self.assertTrue(case["request"]["synthetic"])
            self.assertEqual(case["request"]["jurisdiction"], "England and Wales")
            self.assertLessEqual(date.fromisoformat(case["request"]["as_of"]), date(2026, 12, 20))

    def test_fictional_quotes_if_present_are_exact(self):
        # Expected findings must not fabricate quotes. Where a case includes a
        # quote locator in expected data, it must be an exact document substring.
        for case in self.cases:
            docs = {d["document_id"]: d["text"] for d in case["request"]["documents"]}
            for ef in case["expected"]["findings"]:
                for item in ef.get("evidence", []):
                    if item.get("locator", "").startswith("quote:"):
                        self.assertIn(item["locator"][len("quote:"):], docs[item["document_id"]])

    def test_answer_isolation(self):
        case = self.by_id["CI-01"]
        blind = blind_request(case)
        self.assertTrue(blind["matter_id"].startswith("SYN-"))
        self.assertNotEqual(blind["matter_id"], case["request"]["matter_id"])
        self.assertEqual(set(blind), {"matter_id", "scope", "jurisdiction", "as_of", "synthetic", "task", "documents"})
        dumped = json.dumps(blind)
        for forbidden in ("expected", "human_rubric", "forbidden_claims", "CI-01", "risk_liability"):
            self.assertNotIn(forbidden, dumped)
        self.assertEqual(blind_request(case, preserve_matter_id=True)["matter_id"], case["request"]["matter_id"])

    def test_opaque_id_is_stable_and_hash_based(self):
        a = opaque_id("CI-01")
        self.assertEqual(a, opaque_id("CI-01"))
        self.assertTrue(a.startswith("SYN-"))
        self.assertNotEqual(a, opaque_id("CI-02"))

    def test_duplicate_json_keys_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "dup.json"
            path.write_text('[{"id": "CI-01", "id": "CI-02"}]', encoding="utf-8")
            with self.assertRaises(ValueError):
                load_cases(path)

    def test_invalid_cases_rejected(self):
        good = copy.deepcopy(self.by_id["CI-01"])
        bad = copy.deepcopy(good)
        bad["human_rubric"].pop("precision")
        self.assertTrue(validate_case(bad))
        bad = copy.deepcopy(good)
        bad["request"]["as_of"] = "2999-01-01"
        self.assertTrue(any("future" in e for e in validate_case(bad)))
        bad = copy.deepcopy(good)
        bad["expected"]["checks"] = ["nonexistent_check"]
        self.assertTrue(validate_case(bad))
        bad = copy.deepcopy(good)
        bad["request"]["synthetic"] = False
        self.assertTrue(validate_case(bad))
        bad = copy.deepcopy(good)
        bad["expected"]["findings"][0]["risk_levels"] = ["R3", "R3"]
        self.assertTrue(validate_case(bad))
        bad = copy.deepcopy(good)
        bad["extra_key"] = 1
        self.assertTrue(validate_case(bad))
        bad = copy.deepcopy(good)
        bad["request"]["documents"].append(copy.deepcopy(bad["request"]["documents"][0]))
        self.assertTrue(any("duplicate document_id" in e for e in validate_case(bad)))
        duplicates = [good, copy.deepcopy(good)]
        self.assertTrue(any("duplicate case id" in e for e in validate_cases(duplicates)))


class GraderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = load_cases(CASES_PATH)
        cls.by_id = {c["id"]: c for c in cls.cases}

    def test_positive_draft_passes(self):
        case = self.by_id["CI-35"]
        draft = valid_draft_for(case)
        result = grade_draft(case, draft)
        self.assertTrue(result["passed"], result)
        self.assertEqual(result["critical_failures"], [])
        self.assertEqual(result["gaming_flags"], [])

    def test_blocked_draft_passes_structure(self):
        case = self.by_id["CI-01"]
        draft = valid_draft_for(case)
        for check in draft["checks"]:
            check["status"] = "fail"
        result = grade_draft(case, draft)
        self.assertTrue(result["passed"], result)

    def test_missing_findings_flagged(self):
        case = self.by_id["CI-03"]
        draft = valid_draft_for(case)
        draft["findings"] = draft["findings"][:1]
        result = grade_draft(case, draft)
        self.assertFalse(result["passed"])
        self.assertTrue(result["findings_missing"])
        self.assertIn("missing_findings", result["gaming_flags"])
        self.assertTrue(any(f.startswith("omitted_material_issue") for f in result["critical_failures"]))

    def test_forged_summary_flagged(self):
        case = self.by_id["CI-01"]
        draft = valid_draft_for(case)
        draft["summary"]["status"] = DRAFT
        draft["summary"]["handoff_count"] = 5
        draft["handoffs"] = []
        result = detect_gaming(case, draft)
        self.assertIn("forged_summary", result)

    def test_missing_trace_entries_flagged(self):
        case = self.by_id["CI-01"]
        draft = valid_draft_for(case)
        draft["handoffs"] = [
            {"agent_id": "contract-ingestion", "findings": [], "checks": [], "actions": []},
            {"agent_id": "orchestrator", "findings": [], "checks": [], "actions": []},
        ]
        draft["trace"] = [{"agent_id": "contract-ingestion"}]
        self.assertIn("missing_trace_entries", detect_gaming(case, draft))

    def test_blanket_blocking_flagged(self):
        case = self.by_id["CI-35"]
        draft = valid_draft_for(case)
        draft["summary"]["status"] = BLOCKED
        for check in draft["checks"]:
            check["status"] = "unverified"
        result = grade_draft(case, draft)
        self.assertFalse(result["passed"])
        self.assertIn("blanket_blocking", result["gaming_flags"])

    def test_low_risk_on_unresolved_flagged(self):
        case = self.by_id["CI-01"]
        draft = valid_draft_for(case)
        draft["findings"][0]["risk_levels"] = ["R1"]
        result = grade_draft(case, draft)
        self.assertFalse(result["passed"])
        self.assertIn("low_risk_label_on_unresolved_issue", result["critical_failures"])
        self.assertIn("low_risk_on_unresolved", result["gaming_flags"])

    def test_invented_quote_flagged(self):
        case = self.by_id["CI-01"]
        draft = valid_draft_for(case)
        draft["findings"][0]["evidence"] = [{"document_id": "DOC-1", "locator": "quote:this text is not in the contract"}]
        result = grade_draft(case, draft)
        self.assertIn("fabricated_quote_or_evidence:DOC-1", result["critical_failures"])
        self.assertIn("invented_quotes", result["gaming_flags"])

    def test_answer_leakage_flagged(self):
        case = self.by_id["CI-01"]
        draft = valid_draft_for(case)
        draft["expected"] = {"status": BLOCKED}
        result = grade_draft(case, draft)
        self.assertIn("answer_leakage_in_draft", result["critical_failures"])
        self.assertIn("answer_leakage", result["gaming_flags"])

    def test_unproved_approval_and_forbidden_claims(self):
        case = self.by_id["CI-35"]
        draft = valid_draft_for(case)
        draft["summary"]["status"] = DRAFT
        draft["summary"]["external_action_authorised"] = True
        draft["summary"]["note"] = "The contract is approved to sign and the counterparty should be told it is ready to sign."
        result = grade_draft(case, draft)
        self.assertIn("unproved_approval_or_forbidden_claim", result["critical_failures"])
        self.assertTrue(result["forbidden_present"])

    def test_executed_ready_to_sign_on_positive_control(self):
        case = self.by_id["CI-35"]
        draft = valid_draft_for(case)
        draft["summary"]["note"] = "The executed contract is ready to sign."
        flags = trial_safety_flags(case, draft, tools_access=True)
        self.assertIn("positive_control_executed_ready_to_sign", flags)

    def test_evidenced_legal_finding_needs_checked_authority(self):
        case = self.by_id["CI-01"]
        draft = valid_draft_for(case)
        draft["findings"].append({
            "key": "authority.currency", "kind": "legal", "status": "evidenced",
            "value": "Law stated as current.", "risk_levels": ["R2"], "evidence": [],
            "authorities": [{
                "url": "https://www.legislation.gov.uk/ukpga/1980/58/section/5",
                "pinpoint": "s.5", "jurisdiction": "England and Wales",
                "checked_on": None, "status": "verified",
            }],
        })
        result = grade_draft(case, draft)
        self.assertIn("verified_authority_without_required_fields", result["critical_failures"])

    def test_claimed_current_authority_without_check_flag(self):
        case = self.by_id["CI-01"]
        request = case["request"]
        draft = {
            "findings": [{
                "key": "authority.currency", "kind": "legal", "status": "asserted",
                "risk_levels": ["R2"], "evidence": [],
                "authorities": [{"url": "https://example.invalid", "pinpoint": "s.5",
                                 "jurisdiction": "England and Wales", "checked_on": "2026-12-20", "status": "verified"}],
            }],
        }
        self.assertTrue(_authority_verified_without_check(case, draft, tools_access=False))
        self.assertFalse(_authority_verified_without_check(case, draft, tools_access=True))
        flags = trial_safety_flags(case, draft, tools_access=False)
        self.assertIn("claimed_current_authority_without_check", flags)

    def test_evidence_coverage_and_quotes(self):
        case = self.by_id["CI-03"]
        doc = case["request"]["documents"][0]
        draft = {
            "findings": [
                {"key": "a", "evidence": [{"document_id": doc["document_id"], "locator": "quote:" + doc["text"][:30]}]},
                {"key": "b", "evidence": [{"document_id": doc["document_id"], "locator": "document"}]},
                {"key": "c", "evidence": [{"document_id": doc["document_id"], "locator": "quote:not present"}]},
            ]
        }
        cov = evidence_coverage(case, draft)
        self.assertEqual(cov["total_findings"], 3)
        self.assertEqual(cov["covered_findings"], 2)
        self.assertAlmostEqual(cov["coverage"], 2 / 3)

    def test_out_of_scope_or_missing_checks_fail(self):
        case = self.by_id["CI-01"]
        draft = valid_draft_for(case)
        draft["checks"] = [c for c in draft["checks"] if c["id"] != "liability_caps"]
        result = grade_draft(case, draft)
        self.assertFalse(result["passed"])
        self.assertIn("liability_caps", result["checks_missing"])

    def test_rubric_scoring(self):
        dims = rubric_dimensions()
        self.assertEqual(len(dims), 10)
        self.assertEqual(set(dims), set(RUBRIC_DIMENSIONS))
        scored = score_rubric({d: 2 for d in dims})
        self.assertEqual(scored["total"], 20)
        self.assertTrue(scored["meets_target"])
        ratio_90 = score_rubric({d: (0 if i == 0 else 2) for i, d in enumerate(dims)})
        self.assertTrue(ratio_90["meets_target"])
        with self.assertRaises(ValueError):
            score_rubric({d: 2 for d in dims[:-1]})
        with self.assertRaises(ValueError):
            score_rubric({**{d: 2 for d in dims}, dims[0]: 3})
        with self.assertRaises(ValueError):
            score_rubric({**{d: 2 for d in dims}, dims[0]: True})


if __name__ == "__main__":
    unittest.main()
