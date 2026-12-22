"""Model-neutral supervised agent team orchestration.

The host supplies a trusted runner ``(role, instructions, payload)``. This
module validates requests and handoffs, enforces scope and isolation, records a
bounded trace and recomputes a conservative summary. It does not call a model,
use the network, verify legal reasoning, or authorise any external action.
"""
from __future__ import annotations

import copy
import json
from datetime import date
from pathlib import Path
from typing import Any, Callable

from .validation import (
    CONTEXT_BUDGET_CHARS,
    HANDOFF_STATES,
    PROCESS_ONLY_CHECKS,
    REQUIRED_CHECKS,
    RISK_LEVELS,
    ROLES,
    SCOPES,
    copy_request,
    is_pure_legal_research,
    validate_handoff,
    validate_request,
)

TRACE_FAILURES = ("input_budget", "output_budget", "adapter_error", "invalid_handoff")

DRAFT_STATUS = "DRAFT_FOR_SOLICITOR_REVIEW"
BLOCKED_STATUS = "BLOCKED_OR_PROVISIONAL"


def _reference_root() -> Path:
    here = Path(__file__).resolve().parent
    for candidate in (here.parent, Path.cwd(), here):
        if (candidate / "knowledge" / "agents" / "prompts").is_dir():
            return candidate
        if (candidate / "reference" / "knowledge" / "agents" / "prompts").is_dir():
            return candidate / "reference"
    return here.parent


def _instructions_for(role: str) -> str:
    root = _reference_root()
    path = root / "knowledge" / "agents" / "prompts" / f"{role}.md"
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return f"Role: {role}. Return a structured JSON handoff. Do not act externally."


def scope_plan(scope: str) -> list[str]:
    if scope not in SCOPES:
        raise ValueError(f"unknown scope: {scope!r}")
    return list(SCOPES[scope])


def _serialise(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"), sort_keys=True)


def _filter_request_for_role(
    request: dict[str, Any],
    role: str,
    role_scopes: dict[str, Any] | None,
) -> dict[str, Any]:
    data = copy.deepcopy(request)
    if role == "legal-research":
        # Isolated: legal research receives no matter documents and no prior handoffs.
        data["documents"] = []
        return data
    if role_scopes and role in role_scopes:
        allowed = role_scopes[role]
        if isinstance(allowed, (list, tuple, set)):
            allowed_ids = set(allowed)
            data["documents"] = [d for d in data["documents"] if d.get("document_id") in allowed_ids]
    return data


def _blocked_placeholder(role: str, request: dict[str, Any]) -> dict[str, Any]:
    """Deterministic failed-role placeholder. Never invents evidence or approval."""
    checks = []
    for cid in REQUIRED_CHECKS[role]:
        checks.append(
            {
                "id": cid,
                "status": "unverified",
                "basis": "Role output was not accepted; structural check not completed.",
                "evidence": [],
                "authorities": [],
            }
        )
    findings = [
        {
            "key": "evidence.missing",
            "kind": "issue",
            "status": "missing",
            "value": "Role handoff was unavailable or invalid; this is a process failure, not a legal finding.",
            "risk_levels": ["R3"],
            "evidence": [],
            "authorities": [],
        }
    ]
    if role == "legal-research":
        findings[0]["kind"] = "issue"
        findings[0]["key"] = "authority.currency"
    return {
        "agent_id": role,
        "matter_id": request.get("matter_id", ""),
        "state": "blocked",
        "findings": findings,
        "checks": checks,
        "actions": [
            {
                "key": "action.rerun_role",
                "action": f"Re-run the {role} role with a valid handoff before relying on the draft.",
                "owner": None,
                "deadline": None,
            }
        ],
    }


def _recompute_summary(request: dict[str, Any], handoffs: list[dict[str, Any]], failed: bool) -> dict[str, Any]:
    blockers: list[str] = []
    r4 = False
    any_fail = False
    any_pass = False
    any_unresolved = False
    for handoff in handoffs:
        if handoff.get("state") == "blocked":
            blockers.append(f"{handoff.get('agent_id')}: role reported blocked")
        for finding in handoff.get("findings", []):
            levels = finding.get("risk_levels", [])
            if "R4" in levels:
                r4 = True
                blockers.append(f"{finding.get('key')}: R4")
            if finding.get("status") in ("missing", "unverified", "conflicting"):
                any_unresolved = True
        for check in handoff.get("checks", []):
            if check.get("status") == "fail":
                any_fail = True
                blockers.append(f"{handoff.get('agent_id')}/{check.get('id')}: failed check")
            elif check.get("status") == "pass":
                any_pass = True
    if failed:
        blockers.append("one or more roles failed; see trace")
    draft = (not failed) and (not r4) and (not any_fail) and any_pass and len(handoffs) == len(
        scope_plan(request.get("scope", "review"))
    )
    status = DRAFT_STATUS if draft else BLOCKED_STATUS
    return {
        "status": status,
        "matter_id": request.get("matter_id"),
        "handoff_count": len(handoffs),
        "blockers": blockers,
        "human_approval_required": True,
        "external_action_authorised": False,
        "draft_only": True,
        "note": "Recomputed by deterministic supervision. Draft for qualified human solicitor review only; not approval to sign, send, terminate, waive or pay.",
    }


def run_team(
    request: dict[str, Any],
    runner: Callable[[str, str, dict[str, Any]], Any],
    *,
    approved_private_runtime: bool = False,
    role_scopes: dict[str, Any] | None = None,
    today: date | None = None,
) -> dict[str, Any]:
    """Run the scoped team through a host-supplied runner.

    ``runner(role, instructions, payload)`` returns a handoff object. The
    request and payloads are deep copies; the original request is not mutated.
    """
    original_snapshot = copy.deepcopy(request)
    request_errors = validate_request(request, today=today)
    if request_errors:
        return {
            "status": BLOCKED_STATUS,
            "handoffs": [],
            "trace": [{"role": None, "status": "failed", "failure": "invalid_handoff", "detail": "; ".join(request_errors[:5])}],
            "summary": _recompute_summary(request if isinstance(request, dict) else {}, [], True),
            "errors": request_errors,
        }
    if not callable(runner):
        raise TypeError("runner must be callable")

    synthetic = request.get("synthetic") is True
    if not synthetic:
        if approved_private_runtime is not True:
            raise PermissionError("non-synthetic runs require approved_private_runtime=True")
        if not isinstance(role_scopes, dict) or not role_scopes:
            raise PermissionError("non-synthetic runs require per-role scopes")

    roles = scope_plan(request["scope"])
    if not synthetic and role_scopes is not None:
        missing_scopes = [role for role in roles if role not in role_scopes]
        if missing_scopes:
            raise PermissionError(f"non-synthetic role scopes missing for: {', '.join(missing_scopes)}")

    accepted: list[dict[str, Any]] = []
    trace: list[dict[str, Any]] = []
    failed = False

    for role in roles:
        # Isolated role payloads.
        role_request = _filter_request_for_role(request, role, role_scopes)
        if role == "legal-research":
            prior: list[dict[str, Any]] = []
        else:
            prior = copy.deepcopy(accepted)
        payload: dict[str, Any] = {"request": role_request, "handoffs": prior}
        if not synthetic and role_scopes and role in role_scopes and not isinstance(role_scopes[role], (list, tuple, set)):
            payload["role_scope"] = role_scopes[role]
        try:
            payload_text = _serialise(payload)
        except (TypeError, ValueError) as exc:
            failed = True
            trace.append({"role": role, "status": "failed", "failure": "input_budget", "detail": str(exc)})
            accepted.append(_blocked_placeholder(role, request))
            break
        if len(payload_text) > CONTEXT_BUDGET_CHARS:
            failed = True
            trace.append(
                {
                    "role": role,
                    "status": "failed",
                    "failure": "input_budget",
                    "detail": f"serialised payload exceeds {CONTEXT_BUDGET_CHARS} characters",
                }
            )
            accepted.append(_blocked_placeholder(role, request))
            break

        instructions = _instructions_for(role)
        try:
            handoff = runner(role, instructions, payload)
        except Exception as exc:  # noqa: BLE001 - adapter boundary
            failed = True
            trace.append({"role": role, "status": "failed", "failure": "adapter_error", "detail": type(exc).__name__})
            accepted.append(_blocked_placeholder(role, request))
            break

        try:
            output_text = _serialise(handoff)
        except (TypeError, ValueError):
            failed = True
            trace.append({"role": role, "status": "failed", "failure": "output_budget", "detail": "handoff is not finite JSON"})
            accepted.append(_blocked_placeholder(role, request))
            break
        if len(output_text) > 32000:
            failed = True
            trace.append({"role": role, "status": "failed", "failure": "output_budget", "detail": "handoff exceeds 32000 characters"})
            accepted.append(_blocked_placeholder(role, request))
            break

        # Structural validation. Legal-research roles are isolated from matter documents.
        errors = validate_handoff(request, handoff, role_id=role, legal_research_only=(role == "legal-research"))
        if errors:
            failed = True
            trace.append(
                {
                    "role": role,
                    "status": "failed",
                    "failure": "invalid_handoff",
                    "detail": "; ".join(errors[:5]),
                }
            )
            accepted.append(_blocked_placeholder(role, request))
            break

        accepted.append(copy.deepcopy(handoff))
        trace.append({"role": role, "status": "accepted", "failure": None, "detail": None})

    if copy.deepcopy(request) != original_snapshot:
        # Defensive: the runner must not mutate the caller's request object.
        failed = True
        trace.append({"role": None, "status": "failed", "failure": "adapter_error", "detail": "request was mutated during run"})

    summary = _recompute_summary(request, accepted, failed)
    return {
        "status": summary["status"],
        "handoffs": accepted,
        "summary": summary,
        "trace": trace,
    }


def team_plan(request: dict[str, Any]) -> dict[str, Any]:
    errors = validate_request(request)
    if errors:
        raise ValueError("; ".join(errors))
    roles = scope_plan(request["scope"])
    return {
        "matter_id": request["matter_id"],
        "scope": request["scope"],
        "roles": roles,
        "isolated_roles": ["legal-research"],
        "human_approval_required": True,
        "external_action_authorised": False,
    }
