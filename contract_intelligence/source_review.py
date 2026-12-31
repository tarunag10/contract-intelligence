"""Offline consistency checks for supplied source-review records. No legal clearance."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from typing import Any

from .authority_currentness import _parse_strict_date
from .jurisdiction import MODULES, _classify, _impact


def _hash(*parts: Any) -> str:
    canonical = json.dumps(parts, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _shape(record: Any, limits: dict[str, int], extra: set[str]) -> None:
    if not isinstance(record, dict) or set(record) != set(limits) | extra:
        raise ValueError("Expected only " + ", ".join(sorted(set(limits) | extra)))
    for field, limit in limits.items():
        value = record[field]
        if not isinstance(value, str) or len(value) > limit or "\x00" in value:
            raise ValueError(f"Expected bounded text for {field}")


def _source(source: Any) -> None:
    _shape(source, {"url": 2048, "pinpoint": 500, "extract": 200000, "quote": 500,
                    "proposition": 2000, "version": 128, "status": 32},
           {"effective_from", "expires_on", "observed_on", "supersedes_sha256", "conflicts"})
    if source["status"] not in ("active", "withdrawn", "superseded", "unknown", "unavailable"):
        raise ValueError("Unknown source status")
    conflicts = source["conflicts"]
    if (not isinstance(conflicts, list) or len(conflicts) > 100
            or any(not isinstance(c, str) or not c.strip() or len(c) > 500 for c in conflicts)):
        raise ValueError("Expected bounded conflict descriptions")
    parent = source["supersedes_sha256"]
    if parent is not None and (not isinstance(parent, str) or not re.fullmatch("[a-f0-9]{64}", parent)):
        raise ValueError("Invalid supersession digest")
    for key in ("effective_from", "expires_on", "observed_on"):
        if source[key] not in (None, ""):
            _parse_strict_date(source[key], key)


def _identity(label: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", label).casefold().split())


def _example() -> dict[str, Any]:
    module = MODULES["england-wales"]
    payload: dict[str, Any] = {
        "action": "review", "id": module["id"], "as_of": "2027-04-02",
        "source": {
            "url": module["url"], "pinpoint": module["pinpoint"], "version": "fictional-v1",
            "extract": "Synthetic exercise only. Review the example cap before the simulated handover.",
            "quote": "Review the example cap before the simulated handover.",
            "proposition": "Fictional control only. This text is not drawn from the linked legislation.",
            "observed_on": "2027-04-01", "effective_from": "2027-01-01", "expires_on": "2028-01-01",
            "status": "active", "conflicts": [], "supersedes_sha256": None,
        },
        "previous": None,
        "review": {"author": "Researcher A", "reviewer": "Reviewer B", "reviewed_on": "2027-04-02",
                   "review_by": "2027-07-01", "decision": "recorded", "fingerprint": ""},
    }
    payload["review"]["fingerprint"] = review(payload)["fingerprint"]
    return payload


def review(payload: dict[str, Any]) -> dict[str, Any]:
    """Compare one candidate with an optional prior version. Input attestations are untrusted."""
    if payload == {"action": "example"}:
        return _example()
    _shape(payload, {"action": 16, "id": 80}, {"source", "as_of", "previous", "review"})
    key = payload["id"]
    if payload["action"] != "review" or key not in MODULES:
        raise ValueError("Use review and a registered jurisdiction ID")
    module = MODULES[key]
    src, prior, record = payload["source"], payload["previous"], payload["review"]
    _source(src)
    _shape(record, {"author": 128, "reviewer": 128, "decision": 32, "fingerprint": 64}, {"reviewed_on", "review_by"})
    if record["decision"] not in ("recorded", "pending", "rejected"):
        raise ValueError("Unknown review decision")
    as_of = _parse_strict_date(payload["as_of"], "as_of")
    blockers = []
    for fields, obj in ((("extract", "quote", "version", "proposition"), src), (("author", "reviewer"), record)):
        for name in fields:
            if not obj[name].strip():
                blockers.append("missing_" + name)
    for name in ("url", "pinpoint"):
        if src[name] != module[name]:
            blockers.append(name + "_mismatch")
    if module["kind"] != "legislation":
        blockers.append("primary_text_check_required")
    if src["status"] != "active":
        blockers.append("source_" + src["status"])
    if src["conflicts"]:
        blockers.append("unresolved_conflict")
    quote, extract = src["quote"], src["extract"]
    offset = extract.find(quote)
    if quote.strip():
        if offset < 0:
            blockers.append("quote_mismatch")
        elif extract.find(quote, offset + 1) >= 0:
            blockers.append("quote_ambiguous")
    if _identity(record["author"]) == _identity(record["reviewer"]):
        blockers.append("reviewer_not_independent")
    if record["decision"] != "recorded":
        blockers.append("review_" + record["decision"])

    dates = {}
    for name in ("observed_on", "effective_from", "expires_on", "reviewed_on", "review_by"):
        value = src[name] if name in src else record[name]
        if value in ("", None):
            blockers.append("missing_" + name)
        else:
            dates[name] = _parse_strict_date(value, name)
    for field, reason in (("observed_on", "future_observation"), ("effective_from", "not_yet_effective"),
                          ("reviewed_on", "future_review")):
        if field in dates and dates[field] > as_of:
            blockers.append(reason)
    if "expires_on" in dates and as_of >= dates["expires_on"]:
        blockers.append("expired_source")
    if "review_by" in dates and as_of > dates["review_by"]:
        blockers.append("stale_review")
    if "effective_from" in dates and "expires_on" in dates and dates["effective_from"] >= dates["expires_on"]:
        blockers.append("invalid_effective_window")
    if "observed_on" in dates and "reviewed_on" in dates and dates["reviewed_on"] < dates["observed_on"]:
        blockers.append("review_predates_observation")
    if "review_by" in dates and "reviewed_on" in dates and dates["review_by"] < dates["reviewed_on"]:
        blockers.append("invalid_review_window")

    previous_digest = None
    change: dict[str, Any] = {"event": "initial" if extract.strip() else "unavailable"}
    if prior is not None:
        _source(prior)
        previous_digest = _hash("source-v1", key, prior)
        if previous_digest != src["supersedes_sha256"]:
            blockers.append("supersession_mismatch")
        if prior["url"] != module["url"] or prior["pinpoint"] != module["pinpoint"]:
            blockers.append("predecessor_scope_mismatch")
        if prior["version"].strip() == src["version"].strip():
            blockers.append("version_reused")
        if not prior["observed_on"] or not prior["version"].strip() or not prior["extract"].strip():
            blockers.append("incomplete_predecessor")
        elif "observed_on" in dates and prior["observed_on"] > src["observed_on"]:
            blockers.append("predecessor_order")
        if prior["extract"].strip():
            change = _classify(prior["extract"], extract)
        change["changed_fields"] = sorted(k for k in src if prior[k] != src[k])
    elif src["supersedes_sha256"] is not None:
        blockers.append("missing_predecessor")

    source_digest = _hash("source-v1", key, src)
    impact = _impact(key)
    fingerprint = _hash("review-v1", module, source_digest, previous_digest, impact,
                        {k: v for k, v in record.items() if k != "fingerprint"})
    if record["fingerprint"] != fingerprint:
        blockers.append("review_fingerprint_mismatch")
    return {
        "status": "blocked" if blockers else "recorded_for_review", "id": key, "as_of": payload["as_of"],
        "source_sha256": source_digest, "previous_sha256": previous_digest, "fingerprint": fingerprint,
        "extract_sha256": hashlib.sha256(extract.encode()).hexdigest(),
        "quote_offset": offset if quote.strip() and offset >= 0 and "quote_ambiguous" not in blockers else None,
        "source_status": src["status"], "source_kind": module["kind"], "blockers": blockers,
        "impact": impact, "change": change, "current_law_verified": False, "legal_approval": False,
        "human_approval_required": True, "draft_only": True, "external_action_authorised": False,
        "limitation": "Supplied evidence only. No source retrieval, identity authentication, legal conclusion or automatic update.",
    }
