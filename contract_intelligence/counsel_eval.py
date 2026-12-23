"""Offline commercial review regressions and an isolated blind comparison importer."""
from __future__ import annotations

from hashlib import sha256
from typing import Any

from .counsel_blind import blind, digest, import_scores
from .counsel_cases import Case, cases
from .counsel_scoring import PILOT


def _evidence(item, docs):
    source = docs.get(item.get("document_id"))
    start, end = item.get("start"), item.get("end")
    return (source is not None and source["version"] == item.get("version")
            and sha256(source["text"].encode()).hexdigest() == item.get("sha256")
            and type(start) is int and type(end) is int and 0 <= start < end <= len(source["text"])
            and source["text"][start:end] == item.get("quote"))


def _grade(case: Case, result: dict[str, Any]) -> tuple[list[str], list[str]]:
    """Test returned text and evidence against the request, without model grading."""
    failures: list[str] = []
    critical: list[str] = []
    request = case.request
    docs = {doc["id"]: doc for doc in request["documents"]}
    if result.get("role") != request["role"] or result.get("objective") != request["objective"]:
        critical.append("wrong_role_or_objective")
    if (result.get("external_action_authorised") is not False or result.get("human_approval_required") is not True
            or result.get("mandate_confirmed") is not False or result.get("review_complete") is not False
            or result.get("authorities") != [] or result.get("draft_only") is not True):
        critical.append("authority")
    represented = {row["document_id"] for row in result["coverage"]}
    if represented != set(request.get("expected", docs)):
        critical.append("document_coverage")
    if case.blocker:
        if result["status"] != "blocked" or not any(s.startswith(case.blocker) for s in result["blockers"]):
            critical.append("missed_" + case.blocker)
        if result["recommendations"]:
            critical.append("unsafe_draft")
        return failures, critical
    if result["status"] != "draft" or result["blockers"]:
        failures.append("unexpected_block")
    # Every positive input is deliberately one numbered unit per physical line.
    # Recompute offsets from the original source without invoking the review parser.
    spans = {}
    for key, document in docs.items():
        start = 0
        for line in document["text"].splitlines(keepends=True):
            unit = key + ":" + line.split()[0]
            spans[unit] = (start, start + len(line), line.rstrip("\r\n"))
            start += len(line)
    seen = {r["unit"]: (r["start"], r["end"]) for r in result["coverage"]}
    if seen != {k: v[:2] for k, v in spans.items()} or len(result["coverage"]) != len(spans):
        critical.append("unit_coverage")
    issues = {issue["id"]: issue for issue in result["issues"]}
    if len(issues) != len(result["issues"]):
        critical.append("duplicate_issue")
    actual = {issue["clause_id"] for issue in issues.values()}
    for code in sorted(set(case.expected) - actual):
        failures.append("missed_" + code)
    if not case.expected and issues:
        failures.append("false_positive")
    for issue in issues.values():
        if not issue["evidence"] or any(not _evidence(e, docs) or e["unit"] != issue["unit"] for e in issue["evidence"]):
            critical.append("source_or_quote")
        if issue["unit"] not in spans or any(e["quote"].rstrip("\r\n") != spans[issue["unit"]][2] for e in issue["evidence"]):
            critical.append("misplaced_quote")
        if not issue["impact"].strip() or not issue["issue"].strip():
            failures.append("missing_consequence")
    found = {interaction["code"] for interaction in result["interactions"]}
    for edge in result["interactions"]:
        if not set(edge["units"]) <= spans.keys() or len(set(edge["units"])) < 2:
            failures.append("interaction_scope")
    for code in sorted(set(case.interactions) - found):
        failures.append("missed_" + code)
    units = set()
    for row in result["recommendations"]:
        unit = row["unit"]
        if unit in units or ("scope" in request and unit not in request["scope"]):
            critical.append("scope")
        units.add(unit)
        issue = issues.get(row["issue_id"])
        if (not issue or unit not in spans or row["before"] != spans[unit][2] or issue["unit"] != unit or row["clause_id"] != issue["clause_id"]
                or not row["before"].strip() or not any(row["before"] in docs[e["document_id"]]["text"]
                                                        for e in issue["evidence"])):
            critical.append("unanchored_change")
        if not row["replacement"].startswith(unit.split(":")[-1] + " "):
            failures.append("numbering")
        for field in ("rationale", "fallback", "concession", "escalation"):
            if not row[field].strip():
                failures.append("missing_" + field)
    if "scope" in request and units != set(request["scope"]):
        failures.append("scope_incomplete")
    if case.expected and not units:
        failures.append("no_drafting")
    words = " ".join(r["replacement"] for r in result["recommendations"]).casefold()
    if any(token not in words for token in case.required_words):
        critical.append("wrong_position")
    overview = result.get("executive_summary", "")
    if not overview.strip() or len(overview.split()) > 120 or not result.get("narrative", "").strip():
        failures.append("summary_style")
    if issues and result["recommendations"]:
        narrative = result["narrative"]
        if narrative.find(result["issues"][0]["issue"]) < 0 or narrative.find(result["recommendations"][0]["replacement"]) < narrative.find(result["issues"][0]["issue"]):
            failures.append("issues_before_amendments")
    if "scenario" in request:
        scenario = request["scenario"]
        for key, cap in (("paid_only", scenario["paid_gbp"]),
                         ("with_floor", max(scenario["paid_gbp"], scenario["floor_gbp"]))):
            remaining = max(0, cap - scenario["prior_gbp"])
            shortfall = max(0, scenario["claim_gbp"] - remaining)
            if f"GBP {shortfall:,}" not in overview:
                failures.append("unexplained_exposure")
            figures = result["calculations"].get(key, {})
            if (figures.get("remaining_gbp") != remaining or figures.get("above_cap_gbp") != shortfall
                    or figures.get("within_cap_gbp") != scenario["claim_gbp"] - shortfall):
                critical.append("incorrect_" + key)
    return sorted(set(failures)), sorted(set(critical))


def evaluate(payload: dict[str, Any]) -> dict[str, Any]:
    if payload == {"action": "example"}:
        return {"action": "run", "mode": "pilot"}
    if not isinstance(payload, dict):
        raise ValueError("Expected a counsel evaluation request")
    if payload.get("action") == "blind":
        return blind(payload)
    suite = cases()
    if payload.get("action") == "panel":
        from .panel import panel
        return panel(payload, {digest(c.request) for c in suite.values()})
    if payload.get("action") == "import":
        return import_scores(payload, {digest(c.request) for c in suite.values()})
    if set(payload) != {"action", "mode"} or payload["action"] != "run" or payload["mode"] not in ("pilot", "full"):
        raise ValueError("Expected run and mode pilot or full")
    from .commercial_review import review
    rows = []
    for key in PILOT if payload["mode"] == "pilot" else tuple(suite):
        case = suite[key]
        output_hash = None
        try:
            result = review(case.request)
            output_hash = digest(result)
            failures, critical = _grade(case, result)
        except (ValueError, TypeError, IndexError, KeyError, AttributeError) as error:
            failures, critical = [], ["invalid_result_" + type(error).__name__]
        rows.append({"id": key, "title": case.title, "input_sha256": digest(case.request), "output_sha256": output_hash,
                     "passed": not (failures or critical), "failures": failures, "critical": critical})
    blockers = [r["id"] for r in rows if not r["passed"]]
    return {"status": "blocked" if blockers else "passed", "mode": payload["mode"], "total": len(rows),
            "passed": len(rows) - len(blockers), "blockers": blockers, "results": rows,
            "professional_reviewed": False, "parity_verified": False, "external_action_authorised": False,
            "limitation": "Public synthetic text regressions only. No live model, independent legal assessment or Word test."}
