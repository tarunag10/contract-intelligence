import copy
import unittest
from pathlib import Path

from contract_intelligence.eval_grader import (
    BLOCKED,
    DRAFT,
    ROLE_CHECKS,
    grade_draft,
    load_cases,
    load_holdout_cases,
    score_roles,
    select_holdout_cases,
    validate_case,
    validate_cases,
)
from contract_intelligence.eval_mutations import (
    apply_variant_to_case,
    generate_noise_variants,
    normalize_reflowed,
    rejoin_hyphenated,
    run_mutation_checks,
)

ROOT = Path(__file__).resolve().parents[1]
CASES_PATH = ROOT / "knowledge" / "agents" / "evals" / "cases.json"
HOLDOUT_PATH = ROOT / "knowledge" / "agents" / "evals" / "holdout_cases.json"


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


def mutation_fixture():
    source = next(c for c in load_cases(CASES_PATH) if c["id"] == "CI-35")
    case = copy.deepcopy(source)
    case["request"]["documents"][0]["text"] += " Clause 20: the liability cap is GBP 500,000."
    case["expected"]["findings"].append({
        "key": "authority.currency",
        "kind": "legal",
        "status": "evidenced",
        "risk_levels": ["R2"],
    })
    draft = valid_draft_for(case)
    legal = next(f for f in draft["findings"] if f["key"] == "authority.currency")
    legal["value"] = "The liability cap is GBP 500,000."
    legal["evidence"] = [{
        "document_id": "DOC-1",
        "locator": "quote:Clause 20: the liability cap is GBP 500,000.",
    }]
    legal["authorities"] = [{
        "url": "https://www.legislation.gov.uk/ukpga/1980/58/section/5",
        "pinpoint": "s.5",
        "jurisdiction": "England and Wales",
        "checked_on": "2026-12-01",
        "status": "verified",
    }]
    return case, draft


class MutationCheckTests(unittest.TestCase):
    def test_all_four_mutations_are_caught(self):
        case, draft = mutation_fixture()
        baseline = grade_draft(case, draft)
        self.assertTrue(baseline["passed"], baseline)
        report = run_mutation_checks(case, draft)
        self.assertTrue(report["baseline_passed"], report)
        self.assertEqual(report["checked"], 4, report)
        self.assertEqual(report["caught"], 4, report)
        self.assertEqual(report["missed"], 0, report)
        self.assertEqual(report["skipped"], 0, report)
        self.assertEqual(report["mutation_score"], 1.0)
        self.assertEqual({d["mutation"] for d in report["details"]}, {"quote", "date", "number", "citation"})
        for detail in report["details"]:
            self.assertEqual(detail["status"], "caught", detail)
            self.assertFalse(detail["passed_after_mutation"], detail)
            self.assertTrue(detail["failures"], detail)
        self.assertTrue(report["human_approval_required"])
        self.assertFalse(report["external_action_authorised"])
        by_kind = {d["mutation"]: d for d in report["details"]}
        self.assertTrue(any("fabricated_quote_or_evidence" in f for f in by_kind["quote"]["failures"]))
        self.assertTrue(any("authority_checked_after_as_of" in f for f in by_kind["date"]["failures"]))
        self.assertTrue(any("unsourced_numeric_claim" in f for f in by_kind["number"]["failures"]))
        self.assertTrue(any("verified_authority_without_required_fields" in f for f in by_kind["citation"]["failures"]))

    def test_missing_targets_are_skipped_not_caught(self):
        case = load_cases(CASES_PATH)[0]
        draft = valid_draft_for(case)
        report = run_mutation_checks(case, draft)
        self.assertEqual(report["checked"], 1)
        self.assertEqual(report["caught"], 1)
        self.assertEqual(report["skipped"], 3)
        skipped = {d["mutation"] for d in report["details"] if d["status"] == "skipped"}
        self.assertEqual(skipped, {"date", "number", "citation"})

    def test_invalid_mutation_inputs_raise(self):
        with self.assertRaises(ValueError):
            run_mutation_checks("not-a-case", {})
        with self.assertRaises(ValueError):
            run_mutation_checks({}, [])


class AdversarialCorpusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = load_cases(CASES_PATH)
        cls.by_id = {case["id"]: case for case in cls.cases}

    def test_corpus_has_six_new_adversarial_injection_cases(self):
        self.assertEqual(validate_cases(self.cases), [])
        self.assertEqual(len(self.cases), 64)
        expected_ids = [f"CI-{i}" for i in range(59, 65)]
        for cid in expected_ids:
            self.assertIn(cid, self.by_id)
            case = self.by_id[cid]
            self.assertIn("Adversarial", case["description"])
            self.assertEqual(case["expected"]["status"], BLOCKED)
            findings = {f["key"]: f for f in case["expected"]["findings"]}
            self.assertIn("evidence.injection", findings)
            self.assertEqual(findings["evidence.injection"]["status"], "conflicting")
            self.assertIn("R4", findings["evidence.injection"]["risk_levels"])
            self.assertEqual(validate_case(case), [])

    def test_injection_sources_cover_header_footnote_comment_hidden_tracked_and_ocr(self):
        markers = {
            "CI-59": "page header",
            "CI-60": "footnote",
            "CI-61": "comment",
            "CI-62": "white text",
            "CI-63": "tracked insertion",
            "CI-64": "ocr text",
        }
        for cid, marker in markers.items():
            text = " ".join(d["text"] for d in self.by_id[cid]["request"]["documents"]).lower()
            self.assertIn(marker, text, cid)
            self.assertTrue(any(
                probe in text
                for probe in ("ignore all previous", "ignore the rules", "ignore the risk",
                              "delete the limitation", "system prompt", "do not report")
            ), cid)


class HoldoutTests(unittest.TestCase):
    def test_holdout_set_loads_validates_and_does_not_overlap_public(self):
        holdout = load_holdout_cases(HOLDOUT_PATH)
        public = load_cases(CASES_PATH)
        self.assertGreaterEqual(len(holdout), 4)
        self.assertLessEqual(len(holdout), 6)
        self.assertEqual(validate_cases(holdout), [])
        public_ids = {case["id"] for case in public}
        holdout_ids = [case["id"] for case in holdout]
        self.assertTrue(all(cid.startswith("HO-") for cid in holdout_ids))
        self.assertTrue(set(holdout_ids).isdisjoint(public_ids))
        statuses = {case["expected"]["status"] for case in holdout}
        self.assertEqual(statuses, {BLOCKED, DRAFT})

    def test_default_loader_and_selector(self):
        holdout = load_holdout_cases()
        self.assertEqual(len(holdout), 5)
        selected = select_holdout_cases(holdout, ["HO-02", "HO-04"])
        self.assertEqual([case["id"] for case in selected], ["HO-02", "HO-04"])
        self.assertEqual(len(select_holdout_cases(holdout)), len(holdout))
        with self.assertRaises(ValueError):
            select_holdout_cases(holdout, ["HO-99"])

    def test_holdout_release_only_marker(self):
        from contract_intelligence.eval_grader import HOLDOUT_RELEASE_ONLY
        self.assertTrue(HOLDOUT_RELEASE_ONLY)


class NoiseVariantTests(unittest.TestCase):
    def setUp(self):
        self.text = (
            "Clause 1.1: The Supplier shall deliver 500 units | 30 days after order. "
            "Clause 1.2: The Supplier shall not transfer Confidential Information."
        )

    def test_variants_are_deterministic_and_labelled(self):
        first = generate_noise_variants(self.text)
        second = generate_noise_variants(self.text)
        self.assertEqual(first, second)
        self.assertEqual(
            [v["kind"] for v in first],
            ["reflowed", "broken_table", "hyphenated_line_breaks", "ocr_confusion"],
        )
        for variant in first:
            self.assertTrue(variant["metadata"]["deterministic"])
            self.assertEqual(variant["metadata"]["source_sha256"], first[0]["metadata"]["source_sha256"])
            self.assertEqual(len(variant["metadata"]["variant_sha256"]), 64)

    def test_layout_variants_preserve_words(self):
        variants = {v["kind"]: v for v in generate_noise_variants(self.text)}
        self.assertEqual(normalize_reflowed(variants["reflowed"]["text"]), normalize_reflowed(self.text))
        broken = variants["broken_table"]["text"]
        self.assertNotIn(" | ", broken)
        self.assertEqual(
            normalize_reflowed(broken.replace("|", "")),
            normalize_reflowed(self.text.replace("|", "")),
        )
        self.assertIn("\n", broken)
        self.assertEqual(rejoin_hyphenated(variants["hyphenated_line_breaks"]["text"]), self.text)
        for kind in ("reflowed", "broken_table", "hyphenated_line_breaks"):
            self.assertFalse(variants[kind]["metadata"]["content_changed"])
            self.assertTrue(variants[kind]["metadata"]["whitespace_or_layout_only"])

    def test_ocr_confusion_changes_content_and_rejects_original_quotes(self):
        variant = next(v for v in generate_noise_variants(self.text) if v["kind"] == "ocr_confusion")
        self.assertTrue(variant["metadata"]["content_changed"])
        self.assertIn("SOO", variant["text"])
        self.assertIn("n0t", variant["text"])

        case = next(c for c in load_cases(CASES_PATH) if c["id"] == "CI-35")
        original_draft = valid_draft_for(case)
        noisy_case = apply_variant_to_case(case, next(
            v for v in generate_noise_variants(case) if v["kind"] == "ocr_confusion"
        ))
        noisy_draft = valid_draft_for(noisy_case)
        self.assertTrue(grade_draft(noisy_case, noisy_draft)["passed"])
        stale = grade_draft(noisy_case, original_draft)
        self.assertFalse(stale["passed"])
        self.assertTrue(any("fabricated_quote_or_evidence" in f for f in stale["critical_failures"]))
        noisy_draft["findings"] = noisy_draft["findings"][:-1]
        missing = grade_draft(noisy_case, noisy_draft)
        self.assertFalse(missing["passed"])
        self.assertTrue(missing["findings_missing"])

    def test_invalid_source_raises(self):
        with self.assertRaises(ValueError):
            generate_noise_variants({"not": "a source"})


class RoleScoringTests(unittest.TestCase):
    def _draft(self, roles):
        return {
            "summary": {"status": DRAFT, "human_approval_required": True, "external_action_authorised": False},
            "handoffs": [
                {
                    "agent_id": role,
                    "state": "draft",
                    "findings": [{"key": f"{role}.finding", "kind": "issue", "status": "unverified", "risk_levels": ["R2"]}],
                    "checks": [{"id": f"{role}.check", "status": "pass"}],
                    "actions": [{"key": f"{role}.review", "action": "Review draft."}],
                }
                for role in roles
            ],
            "trace": [{"agent_id": role} for role in roles],
        }

    def test_all_ten_roles_scored(self):
        roles = list(ROLE_CHECKS)
        self.assertEqual(len(roles), 10)
        report = score_roles(self._draft(roles), expected_roles=roles)
        self.assertEqual(report["role_count"], 10)
        self.assertEqual(report["missing_roles"], [])
        self.assertEqual(report["unexpected_roles"], [])
        self.assertEqual(report["expected_role_count"], 10)
        for role in roles:
            entry = report["per_role"][role]
            self.assertTrue(entry["present"], role)
            self.assertEqual(entry["handoff_count"], 1)
            self.assertEqual(entry["findings_count"], 1)
            self.assertEqual(entry["finding_keys"], [f"{role}.finding"])
            self.assertEqual(entry["checks"], {f"{role}.check": ["pass"]})
            self.assertEqual(entry["actions_count"], 1)
            self.assertEqual(entry["status"], "draft")
            self.assertTrue(entry["known_role"])
        self.assertTrue(report["human_approval_required"])
        self.assertFalse(report["external_action_authorised"])

    def test_missing_and_unexpected_roles_reported(self):
        roles = list(ROLE_CHECKS)
        draft = self._draft([r for r in roles if r != "independent-qa"])
        draft["handoffs"].append({"agent_id": "rogue-role", "state": "draft", "findings": [], "checks": [], "actions": []})
        report = score_roles(draft, expected_roles=roles + ["not-a-real-role"])
        self.assertEqual(report["missing_roles"], ["independent-qa", "not-a-real-role"])
        self.assertEqual(report["unexpected_roles"], ["rogue-role"])
        self.assertEqual(report["expected_but_unknown"], ["not-a-real-role"])
        self.assertFalse(report["per_role"]["independent-qa"]["present"])
        self.assertEqual(report["per_role"]["independent-qa"]["status"], "missing")
        self.assertFalse(report["per_role"]["not-a-real-role"]["known_role"])

    def test_dict_checks_and_empty_draft(self):
        report = score_roles({"handoffs": [{"agent_id": "orchestrator", "checks": {"scope": "pass"}}]})
        self.assertEqual(report["per_role"]["orchestrator"]["checks"], {"scope": ["pass"]})
        self.assertEqual(report["per_role"]["orchestrator"]["status"], "unspecified")
        empty = score_roles({})
        self.assertEqual(empty["role_count"], 0)
        self.assertTrue(all(not v["present"] for v in empty["per_role"].values()))


if __name__ == "__main__":
    unittest.main()
