"""Offline M01 draft choices for a caller-computed immutable snapshot."""
import re
from typing import Any

_UNITS = ("MSA:8.1", "SLA:2.2")
_VERSIONS = ("v1", "v2", "v3")
_ACTIONS = {"select_draft": _VERSIONS, "reject_counter": ("v3",), "needs_more_facts": (None,)}
_FIELDS = {"unit", "id", "snapshot_sha256", "action", "version", "reviewer", "reason", "supersedes"}


def _digest(value: Any) -> bool:
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value) is not None


def _text(value: Any, limit: int) -> bool:
    return isinstance(value, str) and len(value) <= limit and bool(value.strip())


def _index_changes(changes: Any) -> list[str]:
    if not isinstance(changes, list) or not 1 <= len(changes) <= len(_UNITS):
        raise ValueError("expected non-empty changed units for M01")
    units = []
    for row in changes:
        if not isinstance(row, dict) or set(row) != {"unit", "state", *_VERSIONS}:
            raise ValueError("invalid changed unit fields")
        unit = row["unit"]
        if unit not in _UNITS or unit in units:
            raise ValueError("unknown or duplicate changed unit")
        lines = [row[k] for k in _VERSIONS]
        if not _text(row["state"], 128) or not all(_text(line, 20000) for line in lines):
            raise ValueError("incomplete changed unit")
        if len(set(lines)) == 1:
            raise ValueError("unchanged unit in change inventory")
        units.append(unit)
    return units


def _active_decisions(units: list[str], history: Any) -> dict[str, dict[str, Any]]:
    if not isinstance(history, list) or len(history) > 1000:
        raise ValueError("expected an ordered list of up to 1000 decisions")
    seen = set()
    active: dict[str, dict[str, Any]] = {}
    for n, row in enumerate(history, 1):
        if not isinstance(row, dict) or set(row) != _FIELDS:
            raise ValueError(f"decision {n}: invalid fields")
        unit, key, action = row["unit"], row["id"], row["action"]
        if unit not in units:
            raise ValueError(f"decision {n}: unknown unit")
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,80}", key) or key in seen:
            raise ValueError(f"decision {n}: invalid or duplicate ID")
        if not _digest(row["snapshot_sha256"]) or not _text(row["reviewer"], 128) or not _text(row["reason"], 2000):
            raise ValueError(f"decision {n}: invalid snapshot, reviewer or reason")
        if not isinstance(action, str) or action not in _ACTIONS or row["version"] not in _ACTIONS[action]:
            raise ValueError(f"decision {n}: invalid action or version")
        previous = active[unit]["id"] if unit in active else None
        if row["supersedes"] != previous:
            raise ValueError(f"decision {n}: conflicting or invalid supersession for {unit}")
        active[unit] = row
        seen.add(key)
    return active


def resolve_decisions(changes: Any, history: Any, snapshot_sha256: str) -> dict[str, Any]:
    """Require one explicit current draft selection per supplied change or withhold all."""
    blockers: list[str] = []
    choices = {}
    try:
        if not _digest(snapshot_sha256):
            raise ValueError("invalid matter snapshot SHA-256")
        units = _index_changes(changes)
        active = _active_decisions(units, history)
        for unit in sorted(units):
            row = active.get(unit)
            if row is None:
                blockers.append(f"{unit}: missing decision")
            elif row["snapshot_sha256"] != snapshot_sha256:
                blockers.append(f"{unit}: stale decision")
            elif row["action"] != "select_draft":
                blockers.append(f"{unit}: {row['action']} requires a new draft choice")
            else:
                choices[unit] = row["version"]
    except ValueError as error:
        blockers.append(str(error))
    return {
        "blockers": blockers,
        "selections": {} if blockers else choices,
        "draft_only": True,
        "human_approval_required": True,
        "external_action_authorised": False,
        "limitation": "Caller-supplied history. No verification of identity, authority, source completeness or legal approval.",
    }
