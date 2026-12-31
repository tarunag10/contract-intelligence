"""Verify a plain-text candidate against a separately supplied draft edit scope."""

from __future__ import annotations

import hashlib
import json
import re
from typing import Any

_MAX_TEXT = 2_000_000
_MAX_EDITS = 128


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def proposal_digest(scope: dict[str, Any], patch: dict[str, Any]) -> str:
    """Fingerprint reviewed inputs. This does not create or authenticate a decision."""
    return _sha(json.dumps(["draft-v1", scope, patch], ensure_ascii=False, sort_keys=True,
                           separators=(",", ":"), allow_nan=False))


def _fields(obj: Any, fields: str) -> None:
    if not isinstance(obj, dict) or set(obj) != set(fields.split()):
        raise ValueError(f"Expected exactly these fields: {fields}")


def _identifier(value: Any) -> None:
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}", value):
        raise ValueError("Expected a short ASCII identifier")


def _digest(value: Any) -> None:
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
        raise ValueError("Expected lowercase SHA-256")


def _text(value: Any, limit: int) -> None:
    if not isinstance(value, str) or len(value) > limit or not value.strip() or "\x00" in value:
        raise ValueError("Expected bounded nonblank text without NUL")
    value.encode("utf-8")  # Reject unpaired surrogate escapes.


def _validate_shape(data: dict[str, Any]) -> None:
    _fields(data, "source candidate scope patches eligible")
    _text(data["source"], _MAX_TEXT)
    _text(data["candidate"], _MAX_TEXT)
    scope = data["scope"]
    _fields(scope, "matter_id source_id revision sha256 units")
    _identifier(scope["matter_id"])
    _identifier(scope["source_id"])
    _digest(scope["sha256"])
    if type(scope["revision"]) is not int or not 1 <= scope["revision"] <= 2**53 - 1:
        raise ValueError("Expected positive integer revision")
    units = scope["units"]
    if not isinstance(units, dict) or not 1 <= len(units) <= _MAX_EDITS:
        raise ValueError("Expected authorised unit ranges")
    for target, pair in units.items():
        _identifier(target)
        if (not isinstance(pair, list) or len(pair) != 2 or any(type(x) is not int for x in pair)
                or not 0 <= pair[0] < pair[1] <= len(data["source"])):
            raise ValueError("Invalid unit range")
    end = 0
    for start, stop in sorted(units.values()):
        if start < end:
            raise ValueError("Overlapping authorised units")
        end = stop

    eligible = data["eligible"]
    if not isinstance(eligible, dict) or len(eligible) > _MAX_EDITS:
        raise ValueError("Expected a bounded mapping of eligible patch IDs to digests")
    for key, digest in eligible.items():
        _identifier(key)
        _digest(digest)
    patches = data["patches"]
    if not isinstance(patches, list) or not 1 <= len(patches) <= _MAX_EDITS:
        raise ValueError("Expected a nonempty bounded patch list")
    seen = set()
    for patch in patches:
        _fields(patch, "patch_id issue_id target operation before after")
        for field in ("patch_id", "issue_id", "target"):
            _identifier(patch[field])
        if patch["patch_id"] in seen:
            raise ValueError("Duplicate patch ID")
        seen.add(patch["patch_id"])
        _text(patch["before"], 16_384)
        _text(patch["after"], 16_384)
        if patch["operation"] != "replace_text" or patch["before"] == patch["after"]:
            raise ValueError("Expected a substantive replace_text patch")


def validate_draft(data: dict[str, Any]) -> dict[str, Any]:
    """Check all edits atomically. Return the first blocker without returning document text."""
    _validate_shape(data)
    source, candidate, scope = data["source"], data["candidate"], data["scope"]
    eligible = data["eligible"]
    report: dict[str, Any] = {
        "source_sha256": _sha(source), "candidate_sha256": _sha(candidate),
        "external_action_authorised": False, "draft_only": True,
    }

    def blocked(code: str) -> dict[str, Any]:
        return dict(report, valid=False, blockers=[code], edits=[])

    if report["source_sha256"] != scope["sha256"]:
        return blocked("source_hash_mismatch")
    edits = []
    for patch in data["patches"]:
        key = patch["patch_id"]
        target = patch["target"]
        if target not in scope["units"]:
            return blocked("outside_scope")
        if key not in eligible:
            return blocked("ineligible_patch")
        if proposal_digest(scope, patch) != eligible[key]:
            return blocked("proposal_digest_mismatch")
        low, high = scope["units"][target]
        before = patch["before"]
        offset = source.find(before, low, high)
        if offset < 0:
            return blocked("missing_anchor")
        if source.find(before, offset + 1, high) >= 0:
            return blocked("ambiguous_anchor")
        edits.append((offset, offset + len(before), key, patch["after"]))
    if len(edits) != len(eligible):
        return blocked("missing_patch")

    # Build from immutable original slices. Replacements cannot seed other matches.
    parts: list[str] = []
    ranges = []
    cursor = 0
    for start, stop, key, replacement in sorted(edits):
        if start < cursor:
            return blocked("overlapping_edits")
        parts.extend((source[cursor:start], replacement))
        ranges.append({"patch_id": key, "range": [start, stop], "digest": eligible[key]})
        cursor = stop
    parts.append(source[cursor:])
    if "".join(parts) != candidate:
        return blocked("candidate_mismatch")
    if candidate == source:
        return blocked("no_net_change")
    return dict(report, valid=True, blockers=[], edits=ranges)
