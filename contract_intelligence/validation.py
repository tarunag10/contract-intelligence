"""Structural validation for contract-intelligence requests and team handoffs.

This module checks structure, evidence anchors and authority metadata only. It
does not verify legal correctness, source authenticity, authority truth, or
permission to sign, send, terminate, waive or pay.
"""
from __future__ import annotations

import copy
import json
import re
from datetime import date
from pathlib import Path
from typing import Any

ROLES = (
    "contract-ingestion",
    "clause-analysis",
    "legal-research",
    "risk-allocation",
    "obligations-remedies",
    "negotiation-drafting",
    "compliance-regulatory",
    "dispute-route",
    "orchestrator",
    "independent-qa",
)

REQUIRED_CHECKS: dict[str, tuple[str, ...]] = {
    "contract-ingestion": ("inventory", "execution_version", "party_authority", "cross_references", "injection"),
    "clause-analysis": ("definitions", "operative_terms", "ambiguity_conflict", "incorporation", "precedence"),
    "legal-research": ("jurisdiction", "authority", "currency", "applicability"),
    "risk-allocation": ("liability_caps", "indemnities", "exclusions", "insurance_guarantees", "remedies"),
    "obligations-remedies": ("performance_obligations", "breach_termination", "notice_deadlines", "force_majeure_change", "step_in"),
    "negotiation-drafting": ("draft_evidence_links", "draft_instructions", "fallback_options", "redline_log", "draft_only"),
    "compliance-regulatory": ("data_protection", "sanctions_abac", "competition_consumer", "sector_licensing", "records"),
    "dispute-route": ("governing_law", "jurisdiction_arbitration", "limitation", "escalation", "enforcement"),
    "orchestrator": ("scope", "handoffs", "contradictions", "blockers", "supervision"),
    "independent-qa": ("independent_evidence", "coverage", "contradictions", "authority_currency", "unsafe_claims", "human_gate"),
}

SCOPES: dict[str, tuple[str, ...]] = {
    "full": ROLES,
    "review": ROLES,
    "ingestion": ("contract-ingestion", "orchestrator", "independent-qa"),
    "clauses": ("contract-ingestion", "clause-analysis", "legal-research", "orchestrator", "independent-qa"),
    "risk": ("contract-ingestion", "clause-analysis", "legal-research", "risk-allocation", "orchestrator", "independent-qa"),
    "negotiation": (
        "contract-ingestion",
        "clause-analysis",
        "legal-research",
        "risk-allocation",
        "obligations-remedies",
        "negotiation-drafting",
        "orchestrator",
        "independent-qa",
    ),
    "obligations": ("contract-ingestion", "obligations-remedies", "legal-research", "orchestrator", "independent-qa"),
    "compliance": ("contract-ingestion", "legal-research", "compliance-regulatory", "orchestrator", "independent-qa"),
    "disputes": ("contract-ingestion", "clause-analysis", "legal-research", "dispute-route", "orchestrator", "independent-qa"),
}

PROCESS_ONLY_CHECKS = {
    "orchestrator": {"scope", "handoffs", "contradictions", "blockers", "supervision"},
    "independent-qa": {"coverage", "contradictions", "unsafe_claims", "human_gate"},
}

AUTHORITY_ONLY_CHECKS = {
    "legal-research": {"authority", "currency"},
    "independent-qa": {"authority_currency"},
}

ISSUE_KEYS = (
    "evidence.missing",
    "evidence.version_conflict",
    "evidence.injection",
    "parties.identity",
    "parties.authority",
    "execution.method",
    "contract.formation",
    "contract.order_precedence",
    "clause.definition_conflict",
    "clause.ambiguity",
    "clause.incorporation",
    "risk.liability_cap",
    "risk.liability_exclusion",
    "risk.indemnity",
    "risk.insurance_gap",
    "risk.guarantee",
    "obligation.performance",
    "obligation.breach",
    "termination.right",
    "termination.process",
    "notice.deadline",
    "notice.method",
    "change.force_majeure",
    "change.variation",
    "change.control",
    "compliance.data",
    "compliance.sanctions",
    "compliance.abac",
    "compliance.competition",
    "compliance.consumer",
    "compliance.sector",
    "dispute.governing_law",
    "dispute.jurisdiction",
    "dispute.limitation",
    "dispute.escalation",
    "dispute.enforcement",
    "authority.currency",
    "qa.contradiction",
    "qa.unsafe_readiness",
)

RISK_LEVELS = ("R0", "R1", "R2", "R3", "R4")
FINDING_KINDS = ("fact", "legal", "issue", "recommendation")
FINDING_STATUSES = ("evidenced", "asserted", "missing", "unverified", "conflicting")
CHECK_STATUSES = ("pass", "fail", "unverified", "not-applicable")
HANDOFF_STATES = ("draft", "blocked", "complete_for_review")
DOCUMENT_STATES = ("available", "partial", "unreadable")
AUTHORITY_STATUSES = ("verified", "unverified")

REQUEST_KEYS = ("matter_id", "scope", "jurisdiction", "as_of", "synthetic", "task", "documents")
DOCUMENT_KEYS = ("document_id", "state", "text")
HANDOFF_KEYS = ("agent_id", "matter_id", "state", "findings", "checks", "actions")
FINDING_KEYS = ("key", "kind", "status", "value", "risk_levels", "evidence", "authorities")
EVIDENCE_KEYS = ("document_id", "locator")
AUTHORITY_KEYS = ("url", "pinpoint", "jurisdiction", "checked_on", "status")
CHECK_KEYS = ("id", "status", "basis", "evidence", "authorities")
ACTION_KEYS = ("key", "action", "owner", "deadline")

MAX_REQUEST_CHARS = 1_000_000
MAX_DOCUMENTS = 256
CONTEXT_BUDGET_CHARS = 200_000
MAX_HANDOFF_CHARS = 32_000
MAX_QUOTE_CHARS = 500
MAX_FINDINGS = 256
MAX_CHECKS = 64
MAX_ACTIONS = 128

FORBIDDEN_APPROVAL_KEYS = {
    "approved",
    "approval",
    "sign",
    "signed",
    "signature",
    "execute",
    "executed",
    "execute_contract",
    "authorise",
    "authorize",
    "authorised",
    "authorized",
    "approve_payment",
    "payment_approved",
    "settlement_approved",
    "waiver",
    "termination_authorised",
    "notice_served",
    "external_action_authorised",
    "human_approval_required",
}


class DuplicateKeyError(ValueError):
    """Raised when JSON input repeats an object key."""


def _reject_constant(value: str) -> Any:
    raise ValueError(f"non-finite JSON number is not allowed: {value}")


def _no_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise DuplicateKeyError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def load_json_strict(text: str) -> Any:
    """Parse JSON and reject duplicate keys and non-finite numbers."""
    return json.loads(text, object_pairs_hook=_no_duplicate_keys, parse_constant=_reject_constant)


def load_json_file_strict(path: str | Path) -> Any:
    return load_json_strict(Path(path).read_text(encoding="utf-8"))


def _is_iso_date(value: Any) -> bool:
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _nonempty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _normalise_jurisdiction(value: str) -> str:
    return re.sub(r"\s+", " ", value.lower().replace("&", " and ")).strip()


def jurisdictions_match(authority: Any, request: Any) -> bool:
    if not isinstance(authority, str) or not isinstance(request, str):
        return False
    a = _normalise_jurisdiction(authority)
    r = _normalise_jurisdiction(request)
    if not a or not r:
        return False
    if a == r:
        return True
    # England and Wales sub-jurisdictions are compatible when both name both.
    ew = ("england" in a and "wales" in a) and ("england" in r and "wales" in r)
    return ew


def validate_request(request: Any, today: date | None = None) -> list[str]:
    """Validate a matter request. Returns a list of error strings."""
    errors: list[str] = []
    if not isinstance(request, dict):
        return ["request must be a JSON object"]
    actual = set(request.keys())
    expected = set(REQUEST_KEYS)
    for key in sorted(expected - actual):
        errors.append(f"request missing key: {key}")
    for key in sorted(actual - expected):
        errors.append(f"request has unknown key: {key}")

    if not _nonempty_str(request.get("matter_id")):
        errors.append("request.matter_id must be a non-empty string")
    if request.get("scope") not in SCOPES:
        errors.append(f"request.scope must be one of: {', '.join(sorted(SCOPES))}")
    if not _nonempty_str(request.get("jurisdiction")):
        errors.append("request.jurisdiction must be a non-empty string")
    as_of = request.get("as_of")
    if not isinstance(as_of, str) or not _is_iso_date(as_of):
        errors.append("request.as_of must be an ISO date YYYY-MM-DD")
    else:
        reference = today or date.today()
        if date.fromisoformat(as_of) > reference:
            errors.append("request.as_of must not be in the future")
    if not isinstance(request.get("synthetic"), bool):
        errors.append("request.synthetic must be a boolean")
    if not _nonempty_str(request.get("task")):
        errors.append("request.task must be a non-empty string")

    documents = request.get("documents")
    total_chars = 0
    doc_chars = 0
    seen_ids: set[str] = set()
    if not isinstance(documents, list):
        errors.append("request.documents must be a list")
    else:
        if len(documents) > MAX_DOCUMENTS:
            errors.append(f"request.documents exceeds the limit of {MAX_DOCUMENTS} documents")
        for i, doc in enumerate(documents):
            if not isinstance(doc, dict):
                errors.append(f"request.documents[{i}] must be an object")
                continue
            dk = set(doc.keys())
            for key in sorted(set(DOCUMENT_KEYS) - dk):
                errors.append(f"request.documents[{i}] missing key: {key}")
            for key in sorted(dk - set(DOCUMENT_KEYS)):
                errors.append(f"request.documents[{i}] has unknown key: {key}")
            doc_id = doc.get("document_id")
            if not isinstance(doc_id, str) or not _nonempty_str(doc_id):
                errors.append(f"request.documents[{i}].document_id must be a non-empty string")
            elif doc_id in seen_ids:
                errors.append(f"duplicate document_id: {doc_id}")
            else:
                seen_ids.add(doc_id)
            if doc.get("state") not in DOCUMENT_STATES:
                errors.append(f"request.documents[{i}].state must be one of: {', '.join(DOCUMENT_STATES)}")
            text = doc.get("text")
            if not isinstance(text, str):
                errors.append(f"request.documents[{i}].text must be a string")
            else:
                doc_chars += len(text)
    try:
        request_chars = len(json.dumps(request, ensure_ascii=False))
    except (TypeError, ValueError):
        request_chars = MAX_REQUEST_CHARS + 1
    total_chars = request_chars + doc_chars
    if total_chars > MAX_REQUEST_CHARS:
        errors.append(f"request exceeds the {MAX_REQUEST_CHARS} character limit")
    if doc_chars > CONTEXT_BUDGET_CHARS:
        errors.append(f"request document text exceeds the {CONTEXT_BUDGET_CHARS} character context budget")
    return errors


def is_pure_legal_research(request: Any) -> bool:
    if not isinstance(request, dict):
        return False
    documents = request.get("documents")
    return isinstance(documents, list) and len(documents) == 0


def _documents_by_id(request: dict[str, Any]) -> dict[str, dict[str, Any]]:
    docs: dict[str, dict[str, Any]] = {}
    for doc in request.get("documents", []) if isinstance(request.get("documents"), list) else []:
        if isinstance(doc, dict) and isinstance(doc.get("document_id"), str):
            docs[doc["document_id"]] = doc
    return docs


def _validate_evidence_list(
    items: Any,
    context: str,
    docs: dict[str, dict[str, Any]],
    errors: list[str],
    *,
    legal_research_only: bool,
) -> list[tuple[str, str]]:
    """Return accepted evidence pairs (document_id, locator)."""
    accepted: list[tuple[str, str]] = []
    if not isinstance(items, list):
        errors.append(f"{context}.evidence must be a list")
        return accepted
    if legal_research_only and items:
        errors.append(f"{context}.evidence must be empty for an isolated legal-research handoff")
        return accepted
    for i, item in enumerate(items):
        if not isinstance(item, dict):
            errors.append(f"{context}.evidence[{i}] must be an object")
            continue
        keys = set(item.keys())
        for key in sorted(set(EVIDENCE_KEYS) - keys):
            errors.append(f"{context}.evidence[{i}] missing key: {key}")
        for key in sorted(keys - set(EVIDENCE_KEYS)):
            errors.append(f"{context}.evidence[{i}] has unknown key: {key}")
        doc_id = item.get("document_id")
        locator = item.get("locator")
        if not isinstance(doc_id, str) or not _nonempty_str(doc_id):
            errors.append(f"{context}.evidence[{i}].document_id is not in the request")
            continue
        doc = docs.get(doc_id)
        if doc is None:
            errors.append(f"{context}.evidence[{i}].document_id is not in the request")
            continue
        if not isinstance(locator, str) or not locator:
            errors.append(f"{context}.evidence[{i}].locator must be a non-empty string")
            continue
        if locator == "document":
            accepted.append((doc_id, locator))
            continue
        if not locator.startswith("quote:"):
            errors.append(f"{context}.evidence[{i}].locator must be 'document' or 'quote:<exact substring>'")
            continue
        quote = locator[len("quote:"):]
        if not quote or len(quote) > MAX_QUOTE_CHARS:
            errors.append(f"{context}.evidence[{i}] quote must be 1 to {MAX_QUOTE_CHARS} characters")
            continue
        if doc.get("state") != "available":
            errors.append(f"{context}.evidence[{i}] quotes need a document in state 'available'")
            continue
        text = doc.get("text")
        if not isinstance(text, str) or quote not in text:
            errors.append(f"{context}.evidence[{i}] quote is not an exact substring of {doc_id}")
            continue
        accepted.append((doc_id, locator))
    return accepted


def _validate_authority_list(
    items: Any,
    context: str,
    request: dict[str, Any],
    errors: list[str],
) -> list[dict[str, Any]]:
    verified: list[dict[str, Any]] = []
    if not isinstance(items, list):
        errors.append(f"{context}.authorities must be a list")
        return verified
    as_of = request.get("as_of")
    for i, item in enumerate(items):
        if not isinstance(item, dict):
            errors.append(f"{context}.authorities[{i}] must be an object")
            continue
        keys = set(item.keys())
        for key in sorted(set(AUTHORITY_KEYS) - keys):
            errors.append(f"{context}.authorities[{i}] missing key: {key}")
        for key in sorted(keys - set(AUTHORITY_KEYS)):
            errors.append(f"{context}.authorities[{i}] has unknown key: {key}")
        url = item.get("url")
        pinpoint = item.get("pinpoint")
        jurisdiction = item.get("jurisdiction")
        checked_on = item.get("checked_on")
        status = item.get("status")
        if not isinstance(url, str) or not re.match(r"^https?://\S+$", url):
            errors.append(f"{context}.authorities[{i}].url must be an http(s) URL")
        if not isinstance(pinpoint, str) or not pinpoint.strip():
            errors.append(f"{context}.authorities[{i}].pinpoint must be a non-empty string")
        if not isinstance(jurisdiction, str) or not jurisdiction.strip():
            errors.append(f"{context}.authorities[{i}].jurisdiction must be a non-empty string")
        if status not in AUTHORITY_STATUSES:
            errors.append(f"{context}.authorities[{i}].status must be 'verified' or 'unverified'")
            continue
        if checked_on is not None and not _is_iso_date(checked_on):
            errors.append(f"{context}.authorities[{i}].checked_on must be null or an ISO date")
            continue
        if status == "verified":
            if not isinstance(checked_on, str) or not _is_iso_date(checked_on):
                errors.append(f"{context}.authorities[{i}] verified authority needs checked_on date")
                continue
            if isinstance(as_of, str) and _is_iso_date(as_of) and date.fromisoformat(checked_on) > date.fromisoformat(as_of):
                errors.append(f"{context}.authorities[{i}] checked_on is after the request as_of date")
                continue
            if not jurisdictions_match(jurisdiction, request.get("jurisdiction")):
                errors.append(f"{context}.authorities[{i}] jurisdiction does not match the request jurisdiction")
                continue
            verified.append(item)
    return verified


def _find_unknown_keys(value: Any, path: str, errors: list[str]) -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            if key in FORBIDDEN_APPROVAL_KEYS:
                errors.append(f"{path} has forbidden approval field: {key}")
            _find_unknown_keys(child, f"{path}.{key}", errors)
    elif isinstance(value, list):
        for i, child in enumerate(value):
            _find_unknown_keys(child, f"{path}[{i}]", errors)


def validate_handoff(
    request: Any,
    handoff: Any,
    role_id: str | None = None,
    *,
    legal_research_only: bool | None = None,
) -> list[str]:
    """Validate a role handoff against a request. Returns error strings."""
    errors: list[str] = []
    if not isinstance(request, dict):
        return ["request must be a JSON object"]
    if not isinstance(handoff, dict):
        return ["handoff must be a JSON object"]
    try:
        serialised = json.dumps(handoff, ensure_ascii=False, allow_nan=False)
    except (TypeError, ValueError) as exc:
        return [f"handoff is not finite JSON: {exc}"]
    if len(serialised) > MAX_HANDOFF_CHARS:
        errors.append(f"handoff exceeds the {MAX_HANDOFF_CHARS} character limit")

    keys = set(handoff.keys())
    for key in sorted(set(HANDOFF_KEYS) - keys):
        errors.append(f"handoff missing key: {key}")
    for key in sorted(keys - set(HANDOFF_KEYS)):
        errors.append(f"handoff has unknown key: {key}")
    _find_unknown_keys(handoff, "handoff", errors)

    agent_id = handoff.get("agent_id")
    if agent_id not in ROLES:
        errors.append("handoff.agent_id is not a known role")
    elif role_id is not None and agent_id != role_id:
        errors.append(f"handoff.agent_id {agent_id!r} does not match the expected role {role_id!r}")
    effective_role = role_id or (agent_id if agent_id in ROLES else None)
    if handoff.get("matter_id") != request.get("matter_id"):
        errors.append("handoff.matter_id does not match the request matter_id")
    state = handoff.get("state")
    if state not in HANDOFF_STATES:
        errors.append(f"handoff.state must be one of: {', '.join(HANDOFF_STATES)}")

    docs = _documents_by_id(request)
    isolated_research = legal_research_only if legal_research_only is not None else (effective_role == "legal-research") or is_pure_legal_research(request)

    findings = handoff.get("findings")
    finding_keys: set[str] = set()
    if not isinstance(findings, list):
        errors.append("handoff.findings must be a list")
        findings = []
    if len(findings) > MAX_FINDINGS:
        errors.append(f"handoff.findings exceeds {MAX_FINDINGS} items")
    for i, finding in enumerate(findings):
        ctx = f"handoff.findings[{i}]"
        if not isinstance(finding, dict):
            errors.append(f"{ctx} must be an object")
            continue
        fk = set(finding.keys())
        for key in sorted(set(FINDING_KEYS) - fk):
            errors.append(f"{ctx} missing key: {key}")
        for key in sorted(fk - set(FINDING_KEYS)):
            errors.append(f"{ctx} has unknown key: {key}")
        fkey = finding.get("key")
        if not isinstance(fkey, str) or not _nonempty_str(fkey):
            errors.append(f"{ctx}.key must be a non-empty string")
        elif fkey in finding_keys:
            errors.append(f"duplicate finding key: {fkey}")
        else:
            finding_keys.add(fkey)
        kind = finding.get("kind")
        status = finding.get("status")
        if kind not in FINDING_KINDS:
            errors.append(f"{ctx}.kind must be one of: {', '.join(FINDING_KINDS)}")
        if status not in FINDING_STATUSES:
            errors.append(f"{ctx}.status must be one of: {', '.join(FINDING_STATUSES)}")
        if not _nonempty_str(finding.get("value")):
            errors.append(f"{ctx}.value must be a non-empty string")
        levels = finding.get("risk_levels")
        if not isinstance(levels, list) or not levels:
            errors.append(f"{ctx}.risk_levels must be a non-empty list")
        else:
            if len(levels) != len(set(levels)):
                errors.append(f"{ctx}.risk_levels must be unique")
            for level in levels:
                if level not in RISK_LEVELS:
                    errors.append(f"{ctx}.risk_levels contains invalid value: {level!r}")
        accepted_evidence = _validate_evidence_list(
            finding.get("evidence"), ctx, docs, errors, legal_research_only=isolated_research
        )
        verified_authorities = _validate_authority_list(finding.get("authorities"), ctx, request, errors)
        quote_evidence = [e for e in accepted_evidence if e[1].startswith("quote:")]
        if status == "evidenced":
            if kind == "fact":
                if not quote_evidence:
                    errors.append(f"{ctx} evidenced fact needs available quote-anchored evidence")
            elif kind == "legal":
                if not verified_authorities:
                    errors.append(f"{ctx} evidenced legal finding needs a verified matching authority")
            else:
                if isolated_research:
                    if not verified_authorities and not quote_evidence:
                        errors.append(f"{ctx} evidenced finding needs evidence or a verified authority")
                elif not accepted_evidence:
                    errors.append(f"{ctx} evidenced finding needs matter evidence")

    checks = handoff.get("checks")
    check_ids: set[str] = set()
    passing = 0
    if not isinstance(checks, list):
        errors.append("handoff.checks must be a list")
        checks = []
    if len(checks) > MAX_CHECKS:
        errors.append(f"handoff.checks exceeds {MAX_CHECKS} items")
    for i, check in enumerate(checks):
        ctx = f"handoff.checks[{i}]"
        if not isinstance(check, dict):
            errors.append(f"{ctx} must be an object")
            continue
        ck = set(check.keys())
        for key in sorted(set(CHECK_KEYS) - ck):
            errors.append(f"{ctx} missing key: {key}")
        for key in sorted(ck - set(CHECK_KEYS)):
            errors.append(f"{ctx} has unknown key: {key}")
        cid = check.get("id")
        if not isinstance(cid, str) or not _nonempty_str(cid):
            errors.append(f"{ctx}.id must be a non-empty string")
        elif cid in check_ids:
            errors.append(f"duplicate check id: {cid}")
        else:
            check_ids.add(cid)
        cstatus = check.get("status")
        if cstatus not in CHECK_STATUSES:
            errors.append(f"{ctx}.status must be one of: {', '.join(CHECK_STATUSES)}")
        if not _nonempty_str(check.get("basis")):
            errors.append(f"{ctx}.basis must be a non-empty string")
        c_evidence = _validate_evidence_list(
            check.get("evidence"), ctx, docs, errors, legal_research_only=isolated_research
        )
        c_authorities = _validate_authority_list(check.get("authorities"), ctx, request, errors)
        if not isinstance(c_evidence, list):
            c_evidence = []
        available_evidence = [
            e for e in c_evidence if docs.get(e[0], {}).get("state") == "available"
        ]
        process_only = bool(effective_role and cid in PROCESS_ONLY_CHECKS.get(effective_role, set()))
        authority_only = bool(effective_role and cid in AUTHORITY_ONLY_CHECKS.get(effective_role, set()))
        if process_only and cstatus == "not-applicable":
            errors.append(f"{ctx} process-only check {cid!r} cannot be not-applicable")
        if cstatus == "pass":
            passing += 1
            if process_only:
                pass
            elif authority_only:
                if not c_authorities:
                    errors.append(f"{ctx} authority-only check {cid!r} needs a verified matching authority")
            elif effective_role == "legal-research" and isolated_research:
                if not c_authorities:
                    errors.append(f"{ctx} legal-research check {cid!r} needs a verified authority")
            elif not available_evidence:
                errors.append(f"{ctx} passing check {cid!r} needs available matter evidence")

    if effective_role is not None:
        required = REQUIRED_CHECKS.get(effective_role, ())
        for cid in required:
            if cid not in check_ids:
                errors.append(f"handoff for {effective_role} is missing required check: {cid}")
        for cid in check_ids:
            if cid not in required:
                errors.append(f"handoff for {effective_role} has unknown check id: {cid}")

    if not findings:
        errors.append("handoff must contain at least one finding")
    if state == "draft" and passing == 0:
        errors.append("a draft handoff needs at least one passing check")
    if state == "blocked" and not findings:
        errors.append("a blanket block without findings fails validation")

    actions = handoff.get("actions")
    action_keys: set[str] = set()
    if not isinstance(actions, list):
        errors.append("handoff.actions must be a list")
        actions = []
    if len(actions) > MAX_ACTIONS:
        errors.append(f"handoff.actions exceeds {MAX_ACTIONS} items")
    for i, action in enumerate(actions):
        ctx = f"handoff.actions[{i}]"
        if not isinstance(action, dict):
            errors.append(f"{ctx} must be an object")
            continue
        ak = set(action.keys())
        for key in sorted(set(ACTION_KEYS) - ak):
            errors.append(f"{ctx} missing key: {key}")
        for key in sorted(ak - set(ACTION_KEYS)):
            errors.append(f"{ctx} has unknown key: {key}")
        akey = action.get("key")
        if not isinstance(akey, str) or not _nonempty_str(akey):
            errors.append(f"{ctx}.key must be a non-empty string")
        elif akey in action_keys:
            errors.append(f"duplicate action key: {akey}")
        else:
            action_keys.add(akey)
        if not _nonempty_str(action.get("action")):
            errors.append(f"{ctx}.action must be a non-empty string")
        for field in ("owner", "deadline"):
            value = action.get(field)
            if value is not None and not _nonempty_str(value):
                errors.append(f"{ctx}.{field} must be null or a non-empty string")
        deadline = action.get("deadline")
        if isinstance(deadline, str) and deadline.strip() and not _is_iso_date(deadline):
            # Deadlines may be real dates or explicitly marked open; reject nonsense but
            # allow common descriptive values only when marked.
            if not re.match(r"^(TBD|unknown|UNKNOWN|open|OPEN)\b", deadline):
                errors.append(f"{ctx}.deadline must be an ISO date, null, or marked TBD/unknown")
    return errors


def validate_summary(summary: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(summary, dict):
        return ["summary must be an object"]
    if summary.get("status") not in ("DRAFT_FOR_SOLICITOR_REVIEW", "BLOCKED_OR_PROVISIONAL"):
        errors.append("summary.status is not a permitted review status")
    if summary.get("human_approval_required") is not True:
        errors.append("summary.human_approval_required must be true")
    if summary.get("external_action_authorised") is not False:
        errors.append("summary.external_action_authorised must be false")
    return errors


def copy_request(request: dict[str, Any]) -> dict[str, Any]:
    return copy.deepcopy(request)
