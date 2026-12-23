"""Replay declared text deltas against independently supplied M01 execution records."""
from __future__ import annotations

from datetime import date
import hashlib
import re
from typing import Any

from .readiness import BLOCKED, DRAFT
from .services_workflow import FLAGS

_KEY = re.compile(r"[A-Za-z0-9._-]{1,64}")
_FIELDS = {"id", "version", "sha256", "executed_on", "effective_on", "evidence", "changes"}
_BASE = _FIELDS | {"baseline_version", "baseline_sha256", "amendments"}
_AMENDMENT = _FIELDS | {"base_version", "base_sha256", "result_version", "result_sha256"}


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _date(value: Any) -> str:
    if not isinstance(value, str) or date.fromisoformat(value).isoformat() != value:
        raise ValueError("Expected an ISO calendar date YYYY-MM-DD")
    return value


def _identity(obj: Any) -> tuple[str, str]:
    if (not isinstance(obj, dict)
            or any(not isinstance(obj.get(k), str) or not _KEY.fullmatch(obj[k]) for k in ("id", "version"))):
        raise ValueError("Supply short document and version identifiers")
    return obj["id"], obj["version"]


def _statement(row):
    return (f"Execution recorded for {row['id']} {row['version']} ({row['sha256']}) "
            f"on {row['executed_on']}. Effective from {row['effective_on']}.")


def _example():
    clause = "4.1 The Customer shall pay undisputed invoices within {} days of receipt."
    versions = [clause.format(days) for days in (45, 30, 21, 14)]
    head = "1.1 The framework governs support services.\n"
    baseline, signed, first, second = [head + line for line in versions]
    docs = [{"id": "MSA", "version": "proposal", "text": baseline},
            {"id": "MSA", "version": "signed", "text": signed}]
    execution = {"id": "MSA", "baseline_version": "proposal", "baseline_sha256": _hash(baseline),
                 "version": "signed", "sha256": _hash(signed), "executed_on": "2027-01-02",
                 "effective_on": "2027-01-05", "changes": [{"before": versions[0], "after": versions[1]}], "amendments": []}
    for i, (previous, new, day) in enumerate(((signed, first, "2027-03-01"), (first, second, "2027-07-01")), 1):
        amendment = f"Replace the following text:\n{versions[i]}\nWith:\n{versions[i+1]}"
        docs.append({"id": f"AM{i}", "version": "signed", "text": amendment})
        execution["amendments"].append({
            "id": f"AM{i}", "version": "signed", "sha256": _hash(amendment),
            "executed_on": day, "effective_on": day, "base_version": "signed" if i == 1 else "consolidated-1",
            "base_sha256": _hash(previous), "result_version": f"consolidated-{i}", "result_sha256": _hash(new),
            "changes": [{"before": versions[i], "after": versions[i+1]}]})
    rows = [execution, *execution["amendments"]]
    register = "\n".join(_statement(row) for row in rows)
    docs.append({"id": "REGISTER", "version": "v1", "text": register})
    for row in rows:
        row["evidence"] = {"id": "REGISTER", "version": "v1", "sha256": _hash(register), "quote": _statement(row)}
    return {"action": "review", "as_of": "2027-05-01", "documents": docs, "execution": execution}


class _Blocked(ValueError):
    """Source or replay inconsistency requiring human investigation."""


def _require(test, message):
    if not test:
        raise _Blocked(message)


def _anchor(text, quote):
    start = text.find(quote)
    _require(start >= 0 and text.find(quote, start + 1) == -1, "Missing or ambiguous exact quote")
    return start


def _source(docs, used, ref):
    key = _identity(ref)
    _require(key in docs, f"Missing document {key[0]} {key[1]}")
    source = docs[key]
    _require(_hash(source) == ref.get("sha256"), f"Hash mismatch for {key[0]} {key[1]}")
    used.add(key)
    return source


def _replay(previous, signed, edits, amendment):
    if not isinstance(edits, list) or len(edits) > 64:
        raise ValueError("Use at most 64 changes per step")
    _require(not amendment or edits, "An amendment must identify its textual effect")
    spans = []
    for edit in edits:
        if (not isinstance(edit, dict) or set(edit) != {"before", "after"}
                or any(not isinstance(s, str) or not s.strip() or len(s) > 500 for s in edit.values())):
            raise ValueError("Each change needs exact before and after quotes of 1–500 characters")
        old, new = edit["before"], edit["after"]
        _require(old != new, "Identical replacement")
        start = _anchor(previous, old)
        target = _anchor(signed, new)
        spans.append({"before": old, "after": new, "base_start": start, "base_end": start + len(old),
                      "signed_start": target, "signed_end": target + len(new)})
    ordered = sorted(spans, key=lambda s: s["base_start"])
    cursor = 0
    parts = []
    for span in ordered:
        _require(span["base_start"] >= cursor, "Overlapping predecessor quotes")
        parts.extend([previous[cursor:span["base_start"]], span["after"]])
        cursor = span["base_end"]
    cursor = 0
    for span in sorted(spans, key=lambda s: s["signed_start"]):
        _require(span["signed_start"] >= cursor, "Overlapping replacement evidence")
        cursor = span["signed_end"]
    parts.append(previous[cursor:])
    result = "".join(parts)
    _require(not edits or result != previous, "No net change")
    return result, ordered


def _run(request, rows):
    as_of = _date(request["as_of"])
    raw = request["documents"]
    execution = request["execution"]
    if not isinstance(raw, list) or len(raw) > 128:
        raise ValueError("Use at most 128 source documents")
    docs = {}
    size = 0
    for doc in raw:
        key = _identity(doc)
        if set(doc) != {"id", "version", "text"} or not isinstance(doc["text"], str):
            raise ValueError("Each document needs an ID, version and text")
        _require(key not in docs, "Duplicate document version")
        _require(doc["text"].strip() and "\x00" not in doc["text"], "Unreadable source")
        size += len(doc["text"])
        if size > 2_000_000:
            raise ValueError("Source text limit exceeded")
        docs[key] = doc["text"]
    _require(isinstance(execution, dict) and set(execution) == _BASE, "Incomplete or unexpected execution fields")
    amendments = execution["amendments"]
    if not isinstance(amendments, list) or len(amendments) > 32:
        raise ValueError("Use an ordered chain of at most 32 amendments")
    used = set()
    name = _identity(execution)[0]
    version = execution["baseline_version"]
    text = _source(docs, used, {"id": name, "version": version, "sha256": execution["baseline_sha256"]})
    known = {version}
    signed_keys = {(name, version)}
    evidence_keys = set()
    last_effective = last_execution = ""
    current = None
    for index, step in enumerate([execution, *amendments]):
        is_change = index != 0
        if is_change:
            _require(isinstance(step, dict) and set(step) == _AMENDMENT, "Incomplete or unexpected amendment fields")
            _require(step["base_version"] == version and step["base_sha256"] == _hash(text),
                     "Stale or out-of-order amendment predecessor")
        identity = _identity(step)
        _require(identity not in signed_keys, "Repeated instrument version")
        signed_keys.add(identity)
        signed = _source(docs, used, step)
        executed, effective = _date(step["executed_on"]), _date(step["effective_on"])
        _require(last_execution <= executed <= effective and last_effective < effective,
                 "Conflicting chronology, retrospective effect or simultaneous amendments")
        proof = step["evidence"]
        _require(isinstance(proof, dict) and set(proof) == {"id", "version", "sha256", "quote"}, "Missing execution evidence")
        evidence_keys.add(_identity(proof))
        _require(not evidence_keys.intersection(signed_keys), "Separate execution register required")
        register = _source(docs, used, proof)
        _require(proof["quote"] == _statement(step) and proof["quote"] in register.splitlines(),
                 "Execution register must confirm this exact version, hash and dates")
        offset = _anchor(register, proof["quote"])
        result, changes = _replay(text, signed, step["changes"], is_change)
        if not is_change:
            _require(result == signed, "Undeclared execution changes")
        next_version = step["result_version"] if is_change else step["version"]
        _identity({"id": name, "version": next_version})
        _require(next_version not in known, "Reused consolidated version")
        if is_change:
            _require((name, next_version) not in docs, "Consolidation conflicts with supplied document identity")
            _require(step["result_sha256"] == _hash(result), "Consolidated text hash mismatch")
        known.add(next_version)
        applied = effective <= as_of
        rows.append({"id": identity[0], "version": identity[1], "sha256": step["sha256"],
                     "base_version": version, "base_sha256": _hash(text),
                     "result_version": next_version, "result_sha256": _hash(result), "changes": changes,
                     "executed_on": executed, "effective_on": effective,
                     "state": "applied" if applied else "future",
                     "evidence": dict(proof, start=offset, end=offset + len(proof["quote"]))})
        if applied:
            current = {"id": name, "version": next_version, "text": result}
        last_execution, last_effective = executed, effective
        text, version = result, next_version
    _require(used == docs.keys(), "Unaccounted source documents require review")
    _require(current is not None, "No instrument yet effective at the selected date")
    return current


def reconcile(payload: dict[str, Any]) -> dict[str, Any]:
    """Check a declared chronology. No authentication, legal determination or external action."""
    if payload == {"action": "example"}:
        return _example()
    if (not isinstance(payload, dict) or set(payload) != {"action", "as_of", "documents", "execution"}
            or payload["action"] != "review"):
        raise ValueError("Supply review, as_of, documents and execution")
    rows: list[dict[str, Any]] = []
    blockers = []
    try:
        operative = _run(payload, rows)
    except _Blocked as exc:
        operative = None
        blockers.append(f"Reconciliation stopped after {len(rows)} verified step(s). {exc}")
    return {"as_of": payload["as_of"], "status": "blocked" if blockers else "draft",
            "readiness": BLOCKED if blockers else DRAFT, "blockers": blockers, "rows": rows,
            "operative": operative, "operative_sha256": _hash(operative["text"]) if operative else None,
            "execution_authenticated": False, "legal_effect_verified": False,
            "limitations": ["The caller supplies the inventory, evidence statements, dates and intended changes.",
                            "Confirm originals, capacity, delivery, conditions, precedence and completeness independently."],
            **FLAGS}
