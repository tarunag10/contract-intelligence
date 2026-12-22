"""Effective-date and currentness checks for authority rules and conflict maps.

These checks are structural. They do not verify the law or replace review by a
qualified lawyer. Missing or unverified dates are never silently treated as
current.
"""
from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any

from .knowledge_paths import knowledge_path
from .validation import load_json_file_strict

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SOURCE_INDEX_PATH = ROOT / "knowledge/authorities/source-index.json"
DEFAULT_RULES_PATH = ROOT / "knowledge/authorities/rules.json"
SOURCE_INDEX_REL = "knowledge/authorities/source-index.json"
RULES_REL = "knowledge/authorities/rules.json"
ISO_DATE_PATTERN = __import__("re").compile(r"^\d{4}-\d{2}-\d{2}$")

ACCEPTED_ENGLAND_WALES = {
    "england and wales",
    "england & wales",
    "england",
    "wales",
}
VERIFIED_STATUSES = {"verified", "current", "in_force", "in force"}
CONFLICT_REVIEW_STATUS = "unverified_at_point_of_use"


def _parse_strict_date(value: Any, field_name: str) -> date:
    if not isinstance(value, str) or not ISO_DATE_PATTERN.match(value):
        raise ValueError(f"{field_name} must be a strict ISO date (YYYY-MM-DD): {value!r}")
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"{field_name} is not a valid calendar date: {value!r}") from exc


def _parse_optional_date(value: Any, field_name: str, flags: list[dict[str, str]]) -> date | None:
    if value is None or value == "":
        return None
    if not isinstance(value, str) or not ISO_DATE_PATTERN.match(value):
        flags.append({"code": f"invalid_{field_name}", "message": f"{field_name} is not a strict ISO date: {value!r}", "severity": "error"})
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        flags.append({"code": f"invalid_{field_name}", "message": f"{field_name} is not a valid calendar date: {value!r}", "severity": "error"})
        return None


def _normalise_jurisdiction(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    text = value.strip().lower().replace("&", "and")
    text = " ".join(text.split())
    return text


def _jurisdiction_allowed(value: Any, expected_jurisdiction: str) -> bool:
    expected = _normalise_jurisdiction(expected_jurisdiction)
    if expected in ACCEPTED_ENGLAND_WALES:
        return _normalise_jurisdiction(value) in ACCEPTED_ENGLAND_WALES
    return _normalise_jurisdiction(value) == expected


def validate_rule_dates(
    rule: dict[str, Any],
    as_of: str,
    today: str | date | None = None,
    expected_jurisdiction: str = "England and Wales",
) -> dict[str, Any]:
    """Check one rule against ``as_of`` using only its supplied metadata."""
    if not isinstance(rule, dict):
        raise ValueError("rule must be a JSON object")
    as_of_date = _parse_strict_date(as_of, "as_of")
    if today is None:
        today_date = date.today()
    elif isinstance(today, date):
        today_date = today
    else:
        today_date = _parse_strict_date(today, "today")
    if as_of_date > today_date:
        raise ValueError(f"as_of {as_of} must not be in the future relative to {today_date.isoformat()}")

    flags: list[dict[str, str]] = []

    checked_on_raw = rule.get("checked_on") if "checked_on" in rule else rule.get("last_verified_date")
    effective_from_raw = rule.get("effective_from") if "effective_from" in rule else rule.get("effective_date")
    effective_to_raw = rule.get("effective_to") if "effective_to" in rule else rule.get("withdrawn_on")
    status_raw = rule.get("status") if "status" in rule else rule.get("verification_status")
    jurisdiction_raw = rule.get("jurisdiction")

    checked_on = _parse_optional_date(checked_on_raw, "checked_on", flags)
    effective_from = _parse_optional_date(effective_from_raw, "effective_from", flags)
    effective_to = _parse_optional_date(effective_to_raw, "effective_to", flags)

    if not isinstance(status_raw, str) or not status_raw.strip():
        flags.append({"code": "authority_not_verified", "message": "verification status is missing.", "severity": "warning"})
    elif status_raw.strip().lower() not in VERIFIED_STATUSES:
        flags.append(
            {
                "code": "authority_not_verified",
                "message": f"authority status is {status_raw!r}; verify at point of use.",
                "severity": "warning",
            }
        )

    if checked_on is None:
        if not any(flag["code"] == "invalid_checked_on" for flag in flags):
            flags.append({"code": "missing_checked_on", "message": "checked_on (or last_verified_date) is missing; currency is unverified.", "severity": "warning"})
    else:
        if checked_on > as_of_date:
            flags.append({"code": "checked_on_after_as_of", "message": f"checked_on {checked_on.isoformat()} is after as_of {as_of}.", "severity": "warning"})
        if checked_on > today_date:
            flags.append({"code": "checked_on_in_future", "message": f"checked_on {checked_on.isoformat()} is in the future relative to {today_date.isoformat()}.", "severity": "error"})

    if effective_from is None:
        if not any(flag["code"] == "invalid_effective_from" for flag in flags):
            flags.append({"code": "missing_effective_from", "message": "effective_from (or effective_date) is missing; currency is unverified.", "severity": "warning"})
    elif effective_from > as_of_date:
        flags.append({"code": "not_yet_effective", "message": f"effective_from {effective_from.isoformat()} is after as_of {as_of}.", "severity": "warning"})

    if effective_to is None:
        if not any(flag["code"] == "invalid_effective_to" for flag in flags):
            flags.append({"code": "missing_effective_to", "message": "no effective_to or withdrawn_on date supplied; open-ended currency is unverified.", "severity": "warning"})
    elif effective_to < as_of_date:
        flags.append({"code": "expired", "message": f"effective_to/withdrawn_on {effective_to.isoformat()} is before as_of {as_of}.", "severity": "error"})
    elif effective_to == as_of_date:
        flags.append({"code": "ends_on_as_of_date", "message": f"effective_to/withdrawn_on equals as_of {as_of}; confirm whether it still applies.", "severity": "warning"})

    if expected_jurisdiction:
        if not isinstance(jurisdiction_raw, str) or not jurisdiction_raw.strip():
            flags.append({"code": "missing_jurisdiction", "message": "jurisdiction is missing.", "severity": "warning"})
        elif not _jurisdiction_allowed(jurisdiction_raw, expected_jurisdiction):
            flags.append(
                {
                    "code": "jurisdiction_mismatch",
                    "message": f"jurisdiction {jurisdiction_raw!r} does not match expected {expected_jurisdiction!r}; specialist review required.",
                    "severity": "warning",
                }
            )

    codes = [flag["code"] for flag in flags]
    if any(flag["severity"] == "error" and flag["code"].startswith("invalid_") for flag in flags):
        status = "invalid"
    elif "expired" in codes:
        status = "expired"
    elif "not_yet_effective" in codes:
        status = "not_yet_effective"
    elif any(
        code in codes
        for code in (
            "missing_checked_on",
            "missing_effective_from",
            "missing_effective_to",
            "authority_not_verified",
            "checked_on_after_as_of",
            "checked_on_in_future",
            "missing_jurisdiction",
            "invalid_effective_to",
        )
    ):
        status = "unverified"
    elif codes:
        status = "flagged"
    else:
        status = "in_force"

    return {
        "rule_id": rule.get("id"),
        "as_of": as_of,
        "today": today_date.isoformat(),
        "status": status,
        "in_force": status == "in_force",
        "review_required": status != "in_force",
        "flag_codes": codes,
        "flags": flags,
        "checked_on": checked_on_raw,
        "effective_from": effective_from_raw,
        "effective_to": effective_to_raw,
        "jurisdiction": jurisdiction_raw,
        "verification_status": status_raw,
        "draft_only": True,
        "human_review_required": True,
        "external_action_authorised": False,
        "note": "Currentness check only. It does not verify the law or replace qualified legal review.",
    }


def check_currentness(
    rules_or_doc: Any,
    as_of: str,
    today: str | date | None = None,
    expected_jurisdiction: str = "England and Wales",
) -> dict[str, Any]:
    """Check a list of rules (or a document with a ``rules`` list) at ``as_of``."""
    if isinstance(rules_or_doc, (str, Path)):
        rules_or_doc = load_json_file_strict(Path(rules_or_doc))
    if isinstance(rules_or_doc, dict):
        rules = rules_or_doc.get("rules", [])
    else:
        rules = rules_or_doc
    if not isinstance(rules, list):
        raise ValueError("rules_or_doc must be a list or an object with a rules list")
    # Validate as_of once even when there are no rules.
    as_of_date = _parse_strict_date(as_of, "as_of")
    today_date = date.today() if today is None else (today if isinstance(today, date) else _parse_strict_date(today, "today"))
    if as_of_date > today_date:
        raise ValueError(f"as_of {as_of} must not be in the future relative to {today_date.isoformat()}")
    results = [validate_rule_dates(rule, as_of, today=today_date, expected_jurisdiction=expected_jurisdiction) for rule in rules]
    counts = {
        "total": len(results),
        "in_force": sum(1 for r in results if r["status"] == "in_force"),
        "expired": sum(1 for r in results if r["status"] == "expired"),
        "not_yet_effective": sum(1 for r in results if r["status"] == "not_yet_effective"),
        "unverified": sum(1 for r in results if r["status"] == "unverified"),
        "flagged": sum(1 for r in results if r["status"] == "flagged"),
        "invalid": sum(1 for r in results if r["status"] == "invalid"),
    }
    return {
        "as_of": as_of,
        "today": today_date.isoformat(),
        "expected_jurisdiction": expected_jurisdiction,
        "counts": counts,
        "all_in_force": counts["in_force"] == counts["total"] and counts["total"] > 0,
        "expired_rule_ids": [r["rule_id"] for r in results if r["status"] == "expired"],
        "unverified_rule_ids": [r["rule_id"] for r in results if r["status"] == "unverified"],
        "flagged_rule_ids": [r["rule_id"] for r in results if r["status"] not in ("in_force",)],
        "results": results,
        "review_required": counts["in_force"] != counts["total"],
        "draft_only": True,
        "human_approval_required": True,
        "human_review_required": True,
        "external_action_authorised": False,
        "note": "Rules missing dates or verification are reported unverified. Currentness check only; not legal advice.",
    }


def _load_known_ids(path: str | Path) -> set[str]:
    data = load_json_file_strict(Path(path))
    items = data if isinstance(data, list) else data.get("rules", []) if isinstance(data, dict) else []
    return {str(item.get("id")) for item in items if isinstance(item, dict) and item.get("id") is not None}


def validate_conflict_map(
    conflict_map: Any,
    known_source_ids: set[str] | list[str] | None = None,
    known_rule_ids: set[str] | list[str] | None = None,
) -> dict[str, Any]:
    """Validate structure of the unverified authority conflict map."""
    data = load_json_file_strict(Path(conflict_map)) if isinstance(conflict_map, (str, Path)) else conflict_map
    errors: list[str] = []
    if not isinstance(data, dict):
        return {
            "status": "invalid",
            "errors": ["conflict map must be a JSON object"],
            "counts": {"conflicts": 0},
            "draft_only": True,
            "human_approval_required": True,
            "human_review_required": True,
            "external_action_authorised": False,
        }
    if not isinstance(data.get("version"), (str, int)) or isinstance(data.get("version"), bool) or data.get("version") in ("", None):
        errors.append("version must be a non-empty string or integer")
    note = data.get("note")
    if not isinstance(note, str) or not note.strip():
        errors.append("top-level note must be a non-empty string")
    else:
        lowered_note = note.lower()
        if "review trigger" not in lowered_note or "not a legal conclusion" not in lowered_note:
            errors.append("top-level note must state that entries are a review trigger, not a legal conclusion")
    conflicts = data.get("conflicts")
    if not isinstance(conflicts, list) or not conflicts:
        errors.append("conflicts must be a non-empty list")
        conflicts = []
    if known_source_ids is None:
        try:
            known_source_ids = _load_known_ids(knowledge_path(SOURCE_INDEX_REL))
        except (OSError, ValueError):
            known_source_ids = set()
    if known_rule_ids is None:
        try:
            known_rule_ids = _load_known_ids(knowledge_path(RULES_REL))
        except (OSError, ValueError):
            known_rule_ids = set()
    known_sources = {str(v) for v in known_source_ids}
    known_rules = {str(v) for v in known_rule_ids}
    seen_ids: set[str] = set()
    for index, entry in enumerate(conflicts):
        label = f"conflicts[{index}]"
        if not isinstance(entry, dict):
            errors.append(f"{label} must be an object")
            continue
        cid = entry.get("id")
        if not isinstance(cid, str) or not cid.strip():
            errors.append(f"{label}.id must be a non-empty string")
        elif cid in seen_ids:
            errors.append(f"{label}.id duplicates {cid!r}")
        else:
            seen_ids.add(cid)
        for field in ("topic", "description", "resolution"):
            value = entry.get(field)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"{label}.{field} must be a non-empty string")
        if entry.get("review_status") != CONFLICT_REVIEW_STATUS:
            errors.append(f"{label}.review_status must be {CONFLICT_REVIEW_STATUS!r}")
        review_note = entry.get("review_note")
        if not isinstance(review_note, str) or not review_note.strip():
            errors.append(f"{label}.review_note must be a non-empty string")
        else:
            lowered = review_note.lower()
            if "review trigger" not in lowered or "not a legal conclusion" not in lowered:
                errors.append(f"{label}.review_note must state that it is a review trigger, not a legal conclusion")
        source_ids = entry.get("source_ids")
        if not isinstance(source_ids, list) or not source_ids or not all(isinstance(s, str) and s.strip() for s in source_ids):
            errors.append(f"{label}.source_ids must be a non-empty list of strings")
        else:
            if len(set(source_ids)) != len(source_ids):
                errors.append(f"{label}.source_ids contains duplicates")
            if known_sources:
                for sid in source_ids:
                    if sid not in known_sources:
                        errors.append(f"{label}.source_ids references unknown source {sid!r}")
        rule_ids = entry.get("rule_ids")
        if not isinstance(rule_ids, list) or not all(isinstance(r, str) and r.strip() for r in rule_ids):
            errors.append(f"{label}.rule_ids must be a list of strings")
        elif known_rules:
            for rid in rule_ids:
                if rid not in known_rules:
                    errors.append(f"{label}.rule_ids references unknown rule {rid!r}")
    return {
        "status": "ok" if not errors else "invalid",
        "errors": errors,
        "counts": {
            "conflicts": len(conflicts),
            "review_status": CONFLICT_REVIEW_STATUS,
        },
        "draft_only": True,
        "human_approval_required": True,
        "human_review_required": True,
        "external_action_authorised": False,
        "note": "Conflict map validation is structural. Each entry is a review trigger, not a legal conclusion.",
    }
