"""Ranked draft fallback positions linked to the clause playbook.

This module is negotiation guidance only. It does not state the law and does
not approve wording. Every position remains unverified until a qualified
solicitor checks it at point of use.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

from .knowledge_paths import knowledge_path
from .validation import load_json_file_strict

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_FALLBACK_PATH = ROOT / "knowledge" / "clauses" / "fallback-positions.json"
DEFAULT_PLAYBOOK_PATH = ROOT / "knowledge" / "clauses" / "playbook.json"
FALLBACK_REL = "knowledge/clauses/fallback-positions.json"
PLAYBOOK_REL = "knowledge/clauses/playbook.json"

REQUIRED_FIELDS = (
    "clause_id",
    "preferred",
    "acceptable",
    "fallback",
    "walk_away",
    "rationale",
    "concession_sought",
    "review_status",
)
ALLOWED_FIELDS = set(REQUIRED_FIELDS)
REVIEW_STATUSES = ("unverified_at_point_of_use", "draft")
DRAFT_FLAGS = {
    "human_approval_required": True,
    "external_action_authorised": False,
    "draft_only": True,
}


def _playbook_clause_ids(playbook_path: str | Path | None = None) -> list[str]:
    path = Path(playbook_path) if playbook_path is not None else knowledge_path(PLAYBOOK_REL)
    data = load_json_file_strict(path)
    if not isinstance(data, dict) or not isinstance(data.get("entries"), list):
        raise ValueError("playbook must be an object with an entries list")
    ids: list[str] = []
    for entry in data["entries"]:
        if isinstance(entry, dict) and isinstance(entry.get("clause_id"), str) and entry["clause_id"].strip():
            ids.append(entry["clause_id"].strip())
    if not ids:
        raise ValueError("playbook contains no clause_id values")
    return ids


def validate_fallback_positions(data: Any, playbook_path: str | Path | None = None) -> list[str]:
    """Return structural errors in a fallback-positions document."""
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["fallback positions must be a JSON object"]
    entries = data.get("entries")
    if not isinstance(entries, list):
        return ["fallback positions entries must be a list"]
    if not entries:
        return ["fallback positions entries must not be empty"]

    try:
        playbook_ids = _playbook_clause_ids(playbook_path)
    except (OSError, ValueError) as exc:
        return [f"cannot load playbook: {exc}"]
    playbook_set = set(playbook_ids)
    seen: set[str] = set()
    for index, entry in enumerate(entries):
        ctx = f"entries[{index}]"
        if not isinstance(entry, dict):
            errors.append(f"{ctx} must be an object")
            continue
        keys = set(entry.keys())
        for key in REQUIRED_FIELDS:
            if key not in keys:
                errors.append(f"{ctx} missing key: {key}")
        for key in sorted(keys - ALLOWED_FIELDS):
            errors.append(f"{ctx} has unknown key: {key}")
        clause_id = entry.get("clause_id")
        if not isinstance(clause_id, str) or not clause_id.strip():
            errors.append(f"{ctx}.clause_id must be a non-empty string")
        else:
            clause_id = clause_id.strip()
            if clause_id in seen:
                errors.append(f"duplicate clause_id: {clause_id}")
            else:
                seen.add(clause_id)
            if clause_id not in playbook_set:
                errors.append(f"{ctx}.clause_id is not in the playbook: {clause_id}")
        for field in ("preferred", "acceptable", "fallback", "walk_away", "rationale", "concession_sought"):
            value = entry.get(field)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"{ctx}.{field} must be a non-empty string")
        status = entry.get("review_status")
        if status not in REVIEW_STATUSES:
            errors.append(
                f"{ctx}.review_status must be one of: {', '.join(REVIEW_STATUSES)}"
            )
    missing = [cid for cid in playbook_ids if cid not in seen]
    for clause_id in missing:
        errors.append(f"playbook clause_id is not covered: {clause_id}")
    return errors


def load_fallback_positions(
    path: str | Path | None = None,
    playbook_path: str | Path | None = None,
) -> dict[str, Any]:
    """Load and validate ranked fallback positions."""
    target = Path(path) if path is not None else knowledge_path(FALLBACK_REL)
    data = load_json_file_strict(target)
    errors = validate_fallback_positions(data, playbook_path)
    if errors:
        raise ValueError("invalid fallback positions: " + "; ".join(errors))
    return data


def lookup_fallback(
    clause_id: str,
    path: str | Path | None = None,
    playbook_path: str | Path | None = None,
) -> dict[str, Any]:
    """Return one fallback entry with draft-only flags."""
    if not isinstance(clause_id, str) or not clause_id.strip():
        raise ValueError("clause_id must be a non-empty string")
    data = load_fallback_positions(path, playbook_path)
    needle = clause_id.strip()
    for entry in data["entries"]:
        if entry.get("clause_id") == needle:
            result = copy.deepcopy(entry)
            result.update(DRAFT_FLAGS)
            result["note"] = (
                "Draft negotiation guidance only. Not legal advice and not approval of wording. "
                "Verify at point of use."
            )
            return result
    raise ValueError(f"unknown clause_id: {clause_id}")


def fallback_summary(
    path: str | Path | None = None,
    playbook_path: str | Path | None = None,
) -> dict[str, Any]:
    """Return a CLI-ready summary of all fallback positions."""
    target = Path(path) if path is not None else knowledge_path(FALLBACK_REL)
    try:
        data = load_fallback_positions(target, playbook_path)
    except (OSError, ValueError) as exc:
        return {
            "status": "invalid",
            "errors": [str(exc)],
            **DRAFT_FLAGS,
            "note": "Fallback positions could not be validated. No legal approval is implied.",
        }
    entries = copy.deepcopy(data["entries"])
    return {
        "status": "ok",
        "count": len(entries),
        "clause_ids": [entry["clause_id"] for entry in entries],
        "entries": entries,
        "review_status": data.get("review_status", "unverified_at_point_of_use"),
        "note": "Draft negotiation guidance only. Commercial preferences are separated from legal requirements in each rationale. Not legal advice and not approval of wording.",
        **DRAFT_FLAGS,
    }


def fallback_positions_json(path: str | Path | None = None) -> str:
    """Return validated fallback positions as JSON text."""
    return json.dumps(load_fallback_positions(path), indent=2, ensure_ascii=False) + "\n"
