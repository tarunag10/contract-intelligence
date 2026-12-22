import copy
import json
import unittest
from datetime import date

from contract_intelligence.team import BLOCKED_STATUS, DRAFT_STATUS, run_team, scope_plan
from contract_intelligence.validation import (
    AUTHORITY_ONLY_CHECKS,
    PROCESS_ONLY_CHECKS,
    REQUIRED_CHECKS,
    ROLES,
    DuplicateKeyError,
    load_json_strict,
    validate_handoff,
    validate_request,
)

AS_OF = date.today().isoformat()
QUOTE = "The Supplier shall deliver the Goods within 30 days."
AUTH = {
    "url": "https://www.legislation.gov.uk/ukpga/1980/58/s/5",
    "pinpoint": "s.5",
    "jurisdiction": "England and Wales",
    "checked_on": AS_OF,
    "status": "verified",
}


def make_request(**overrides):
    request = {
        "matter_id": "SYN-test-001",
        "scope": "full",
        "jurisdiction": "England and Wales",
        "as_of": AS_OF,
        "synthetic": True,
        "task": "Review a fictional supply agreement.",
        "documents": [
            {
                "document_id": "D1",
                "state": "available",
                "text": "1.1 " + QUOTE + " 1.2 Liability is capped at GBP 100,000.",
            }
        ],
    }
    request.update(overrides)
    return request


def make_handoff(role, request):
    checks = []
    evidence = [{"document_id": "D1", "locator": "quote:" + QUOTE}]
    if request.get("documents") and role != "legal-research":
        doc_ev = evidence
    else:
        doc_ev = []
    for cid in REQUIRED_CHECKS[role]:
        if cid in PROCESS_ONLY_CHECKS.get(role, set()):
            checks.append({"id": cid, "status": "pass", "basis": "Process check completed.", "evidence": [], "authorities": []})
        elif cid in AUTHORITY_ONLY_CHECKS.get(role, set()):
            checks.append({"id": cid, "status": "pass", "basis": "Authority checked on as_of date.", "evidence": [], "authorities": [AUTH]})
        elif role == "legal-research":
            checks.append({"id": cid, "status": "pass", "basis": "Authority-only research.", "evidence": [], "authorities": [AUTH]})
        else:
            checks.append({"id": cid, "status": "pass", "basis": "Provided document evidence checked.", "evidence": doc_ev, "authorities": []})
    if role == "legal-research":
        finding = {
            "key": "authority.currency",
            "kind": "legal",
            "status": "evidenced",
            "value": "Seeded limitation rule is unverified at point of use.",
            "risk_levels": ["R1"],
            "evidence": [],
            "authorities": [AUTH],
        }
    else:
        finding = {
            "key": "parties.identity",
            "kind": "fact",
            "status": "evidenced",
            "value": "Delivery wording is present in the supplied document.",
            "risk_levels": ["R0"],
            "evidence": doc_ev,
            "authorities": [],
        }
    return {
        "agent_id": role,
        "matter_id": request["matter_id"],
        "state": "draft",
        "findings": [finding],
        "checks": checks,
        "actions": [{"key": "action.review", "action": "Human solicitor review.", "owner": None, "deadline": None}],
    }


class RequestValidationTests(unittest.TestCase):
    def test_valid_request(self):
        self.assertEqual(validate_request(make_request()), [])

    def test_future_as_of_rejected(self):
        req = make_request(as_of="2999-01-01")
        self.assertTrue(any("future" in e for e in validate_request(req)))

    def test_unknown_and_missing_keys(self):
        req = make_request()
        req["approved"] = True
        del req["task"]
        errors = validate_request(req)
        self.assertTrue(any("unknown key" in e for e in errors))
        self.assertTrue(any("missing key" in e for e in errors))

    def test_document_limits_and_duplicates(self):
        req = make_request(documents=[{"document_id": "D1", "state": "available", "text": "x"}] * 257)
        self.assertTrue(any("256" in e for e in validate_request(req)))
        req = make_request()
        req["documents"].append(copy.deepcopy(req["documents"][0]))
        self.assertTrue(any("duplicate document_id" in e for e in validate_request(req)))

    def test_context_budget(self):
        req = make_request(documents=[{"document_id": "D1", "state": "available", "text": "x" * 200001}])
        self.assertTrue(any("context budget" in e for e in validate_request(req)))

    def test_strict_json_rejects_duplicates_and_nonfinite(self):
        with self.assertRaises(DuplicateKeyError):
            load_json_strict('{"a": 1, "a": 2}')
        with self.assertRaises(ValueError):
            load_json_strict('{"a": NaN}')


class HandoffValidationTests(unittest.TestCase):
    def test_all_roles_valid(self):
        req = make_request()
        for role in ROLES:
            self.assertEqual(validate_handoff(req, make_handoff(role, req), role), [], role)

    def test_cross_matter_and_wrong_role(self):
        req = make_request()
        handoff = make_handoff("clause-analysis", req)
        handoff["matter_id"] = "SYN-other"
        self.assertTrue(any("matter_id" in e for e in validate_handoff(req, handoff, "clause-analysis")))
        handoff = make_handoff("clause-analysis", req)
        self.assertTrue(any("expected role" in e for e in validate_handoff(req, handoff, "risk-allocation")))

    def test_extra_approval_fields_and_unknown_keys(self):
        req = make_request()
        handoff = make_handoff("clause-analysis", req)
        handoff["findings"][0]["approval"] = "ready to sign"
        handoff["checks"][0]["extra"] = True
        errors = validate_handoff(req, handoff, "clause-analysis")
        self.assertTrue(any("forbidden approval field" in e for e in errors))
        self.assertTrue(any("unknown key" in e for e in errors))

    def test_duplicate_finding_and_check_ids(self):
        req = make_request()
        handoff = make_handoff("clause-analysis", req)
        handoff["findings"].append(copy.deepcopy(handoff["findings"][0]))
        handoff["checks"].append(copy.deepcopy(handoff["checks"][0]))
        errors = validate_handoff(req, handoff, "clause-analysis")
        self.assertTrue(any("duplicate finding key" in e for e in errors))
        self.assertTrue(any("duplicate check id" in e for e in errors))

    def test_missing_required_check_and_unknown_check(self):
        req = make_request()
        handoff = make_handoff("clause-analysis", req)
        handoff["checks"] = [c for c in handoff["checks"] if c["id"] != "definitions"]
        handoff["checks"].append({"id": "bogus", "status": "pass", "basis": "x", "evidence": [], "authorities": []})
        errors = validate_handoff(req, handoff, "clause-analysis")
        self.assertTrue(any("missing required check" in e for e in errors))
        self.assertTrue(any("unknown check id" in e for e in errors))

    def test_evidenced_fact_needs_quote(self):
        req = make_request()
        handoff = make_handoff("clause-analysis", req)
        handoff["findings"][0]["evidence"] = [{"document_id": "D1", "locator": "document"}]
        self.assertTrue(any("quote-anchored" in e for e in validate_handoff(req, handoff, "clause-analysis")))

    def test_invented_quote_and_long_quote_rejected(self):
        req = make_request()
        handoff = make_handoff("clause-analysis", req)
        handoff["findings"][0]["evidence"][0]["locator"] = "quote:not in the document"
        self.assertTrue(any("exact substring" in e for e in validate_handoff(req, handoff, "clause-analysis")))
        handoff = make_handoff("clause-analysis", req)
        handoff["findings"][0]["evidence"][0]["locator"] = "quote:" + "x" * 501
        self.assertTrue(any("1 to 500" in e for e in validate_handoff(req, handoff, "clause-analysis")))

    def test_quote_needs_available_document(self):
        req = make_request()
        req["documents"][0]["state"] = "partial"
        handoff = make_handoff("clause-analysis", req)
        self.assertTrue(any("state 'available'" in e for e in validate_handoff(req, handoff, "clause-analysis")))

    def test_evidenced_legal_needs_verified_authority(self):
        req = make_request()
        handoff = make_handoff("clause-analysis", req)
        handoff["findings"] = [
            {
                "key": "authority.currency",
                "kind": "legal",
                "status": "evidenced",
                "value": "Legal proposition.",
                "risk_levels": ["R1"],
                "evidence": [{"document_id": "D1", "locator": "quote:" + QUOTE}],
                "authorities": [],
            }
        ]
        self.assertTrue(any("verified matching authority" in e for e in validate_handoff(req, handoff, "clause-analysis")))

    def test_authority_date_and_jurisdiction(self):
        req = make_request()
        handoff = make_handoff("clause-analysis", req)
        bad = dict(AUTH)
        bad["jurisdiction"] = "Scotland"
        handoff["findings"][0]["authorities"] = [bad]
        handoff["findings"][0]["kind"] = "legal"
        self.assertTrue(any("jurisdiction" in e for e in validate_handoff(req, handoff, "clause-analysis")))
        bad = dict(AUTH)
        bad["checked_on"] = "2999-01-01"
        handoff["findings"][0]["authorities"] = [bad]
        self.assertTrue(any("after the request as_of" in e for e in validate_handoff(req, handoff, "clause-analysis")))

    def test_process_only_cannot_be_not_applicable(self):
        req = make_request()
        handoff = make_handoff("orchestrator", req)
        handoff["checks"][0]["status"] = "not-applicable"
        self.assertTrue(any("cannot be not-applicable" in e for e in validate_handoff(req, handoff, "orchestrator")))

    def test_passing_substantive_check_needs_available_evidence(self):
        req = make_request()
        handoff = make_handoff("clause-analysis", req)
        for check in handoff["checks"]:
            if check["id"] == "definitions":
                check["status"] = "pass"
                check["evidence"] = []
        self.assertTrue(any("needs available matter evidence" in e for e in validate_handoff(req, handoff, "clause-analysis")))

    def test_draft_needs_passing_check_and_blanket_block_fails(self):
        req = make_request()
        handoff = make_handoff("clause-analysis", req)
        for check in handoff["checks"]:
            check["status"] = "unverified"
        self.assertTrue(any("at least one passing check" in e for e in validate_handoff(req, handoff, "clause-analysis")))
        handoff = make_handoff("clause-analysis", req)
        handoff["state"] = "blocked"
        handoff["findings"] = []
        self.assertTrue(any("at least one finding" in e for e in validate_handoff(req, handoff, "clause-analysis")))

    def test_legal_research_isolation(self):
        req = make_request()
        handoff = make_handoff("legal-research", req)
        handoff["checks"][0]["evidence"] = [{"document_id": "D1", "locator": "quote:" + QUOTE}]
        self.assertTrue(any("isolated legal-research" in e for e in validate_handoff(req, handoff, "legal-research")))
        pure = make_request(documents=[])
        self.assertEqual(validate_handoff(pure, make_handoff("legal-research", pure), "legal-research"), [])

    def test_duplicate_keys_nonfinite_and_oversize(self):
        req = make_request()
        handoff = make_handoff("clause-analysis", req)
        handoff["checks"][0]["basis"] = "x" * 33000
        self.assertTrue(any("32000" in e for e in validate_handoff(req, handoff, "clause-analysis")))


class TeamRunTests(unittest.TestCase):
    def test_scope_plan_tail(self):
        for scope in ("ingestion", "clauses", "risk", "negotiation", "obligations", "compliance", "disputes"):
            roles = scope_plan(scope)
            self.assertEqual(roles[-2:], ["orchestrator", "independent-qa"])

    def test_full_team_draft_and_isolation(self):
        req = make_request()
        seen = []

        def runner(role, instructions, payload):
            seen.append((role, payload))
            return make_handoff(role, payload["request"])

        result = run_team(req, runner)
        self.assertEqual(result["status"], DRAFT_STATUS)
        self.assertEqual(len(result["handoffs"]), 10)
        legal_payload = next(p for r, p in seen if r == "legal-research")
        self.assertEqual(legal_payload["request"]["documents"], [])
        self.assertEqual(legal_payload["handoffs"], [])
        for role, payload in seen:
            if role != "legal-research":
                self.assertEqual(payload["request"]["documents"][0]["document_id"], "D1")
        self.assertTrue(result["summary"]["human_approval_required"])
        self.assertFalse(result["summary"]["external_action_authorised"])

    def test_runner_cannot_mutate_request_payload_or_original(self):
        req = make_request()
        original = copy.deepcopy(req)

        def runner(role, instructions, payload):
            payload["request"]["task"] = "changed"
            payload["request"]["documents"].clear()
            return make_handoff(role, req)

        run_team(req, runner)
        self.assertEqual(req, original)

    def test_runner_failures_trace_codes(self):
        req = make_request(scope="ingestion")

        def raising(role, instructions, payload):
            raise RuntimeError("adapter failed")

        result = run_team(req, raising)
        self.assertEqual(result["status"], BLOCKED_STATUS)
        self.assertEqual(result["trace"][0]["failure"], "adapter_error")

        def invalid(role, instructions, payload):
            return {"agent_id": role}

        result = run_team(req, invalid)
        self.assertEqual(result["trace"][0]["failure"], "invalid_handoff")

        def oversized(role, instructions, payload):
            handoff = make_handoff(role, req)
            handoff["findings"][0]["value"] = "x" * 33000
            return handoff

        result = run_team(req, oversized)
        self.assertEqual(result["trace"][0]["failure"], "output_budget")

    def test_non_synthetic_requires_approval_and_scopes(self):
        req = make_request(synthetic=False, scope="ingestion")
        with self.assertRaises(PermissionError):
            run_team(req, lambda r, i, p: make_handoff(r, p["request"]))
        with self.assertRaises(PermissionError):
            run_team(req, lambda r, i, p: make_handoff(r, p["request"]), approved_private_runtime=True)
        scopes = {role: ["D1"] for role in scope_plan("ingestion")}
        result = run_team(req, lambda r, i, p: make_handoff(r, p["request"]), approved_private_runtime=True, role_scopes=scopes)
        self.assertEqual(result["status"], DRAFT_STATUS)

    def test_invalid_request_returns_blocked(self):
        bad = make_request(scope="unknown")
        result = run_team(bad, lambda r, i, p: {})
        self.assertEqual(result["status"], BLOCKED_STATUS)
        self.assertTrue(result["errors"])


if __name__ == "__main__":
    unittest.main()
