"""Offline evidence checks for supplied closing conditions, without any closing action."""
from __future__ import annotations

from datetime import date
from graphlib import CycleError, TopologicalSorter
from hashlib import sha256
import re
from typing import Any


def _example() -> dict[str, Any]:
    consent = "The bank must consent to the transfer."
    certificate = "Following consent, the supplier must deliver an insurance certificate."
    notice = "The customer may waive delivery of the migration plan in writing."
    received = "2027-03-01 Bank consent to the transfer received."
    delegation = "2027-02-26 Board empowers the director to waive the migration plan."
    waiver = "2027-03-02 Director waives the migration plan requirement."
    return {
        "action": "review", "as_of": "2027-03-03",
        "documents": [
            {"id": "terms", "version": "v2", "text": "\n".join([consent, certificate, notice])},
            {"id": "records", "version": "v1", "text": "\n".join([received, delegation, waiver])},
        ],
        "conditions": [
            {"id": "bank", "title": "Bank consent", "depends_on": [], "due": "2027-03-01",
             "source": {"id": "terms", "version": "v2", "quote": consent}, "waivable": False,
             "event": {"kind": "satisfied", "date": "2027-03-01", "authority": None,
                       "evidence": {"id": "records", "version": "v1", "quote": received}}},
            {"id": "insurance", "title": "Insurance certificate", "depends_on": ["bank"],
             "source": {"id": "terms", "version": "v2", "quote": certificate},
             "due": "2027-03-02", "waivable": False, "event": None},
            {"id": "plan", "title": "Migration plan", "depends_on": ["bank"], "due": None,
             "source": {"id": "terms", "version": "v2", "quote": notice}, "waivable": True,
             "event": {"kind": "waived", "date": "2027-03-02",
                       "evidence": {"id": "records", "version": "v1", "quote": waiver},
                       "authority": {"date": "2027-02-26",
                                     "evidence": {"id": "records", "version": "v1", "quote": delegation}}}},
        ],
    }


def _shape(value: Any, fields: str) -> None:
    if not isinstance(value, dict) or set(value) != set(fields.split()):
        raise ValueError("Expected exactly " + fields)


def _id(value: Any) -> str:
    if not isinstance(value, str) or not re.fullmatch("[a-zA-Z0-9][a-zA-Z0-9_.-]{0,63}", value):
        raise ValueError("Expected a short identifier")
    return value


def _date(value: Any) -> str:
    if not isinstance(value, str) or date.fromisoformat(value).isoformat() != value:
        raise ValueError("Expected YYYY-MM-DD")
    return value


def _index(rows: Any, fields: str) -> dict[str, Any]:
    if not isinstance(rows, list) or len(rows) > 100:
        raise ValueError("Expected a list of up to 100 entries")
    result = {}
    for row in rows:
        _shape(row, fields)
        key = _id(row["id"])
        if key in result:
            raise ValueError("Duplicate ID. Supply one selected version per document.")
        result[key] = row
    return result


def _cite(docs: dict[str, Any], ref: Any, kind: str, row: dict[str, Any], day: str | None = None) -> None:
    issues = row["issues"]
    if ref is None:
        issues.append(kind + "_missing")
        return
    _shape(ref, "id version quote")
    doc = docs.get(_id(ref["id"]))
    version, quote = _id(ref["version"]), ref["quote"]
    if not isinstance(quote, str) or len(quote) > 500:
        raise ValueError("Expected a quotation up to 500 characters")
    if not doc or not doc["text"].strip():
        issues.append(kind + "_missing_document")
        return
    if doc["version"] != version:
        issues.append(kind + "_wrong_version")
        return
    text = doc["text"]
    start = text.find(quote)
    if not quote.strip() or start < 0:
        issues.append(kind + "_missing_quote")
        return
    if text.find(quote, start + 1) >= 0:
        issues.append(kind + "_ambiguous_quote")
        return
    if day and re.findall(r"(?<!\d)\d{4}-\d{2}-\d{2}(?!\d)", quote) != [day]:
        issues.append(kind + "_date_not_unique_or_missing")
    stop = start + len(quote)
    for prior in row["citations"].values():
        if prior["id"] == doc["id"] and start < prior["end"] and prior["start"] < stop:
            issues.append(kind + "_overlapping_evidence")
    row["citations"][kind] = {**ref, "start": start, "end": stop, "sha256": sha256(text.encode()).hexdigest()}


def _review(item: dict[str, Any], docs: dict[str, Any], as_of: str) -> dict[str, Any]:
    title, due, event = item["title"], item["due"], item["event"]
    if not isinstance(title, str) or not title.strip() or not title.isprintable() or len(title) > 160:
        raise ValueError("Expected a short title")
    if type(item["waivable"]) is not bool:
        raise ValueError("Specify whether waiver is permitted")
    if due is not None:
        _date(due)
    row: dict[str, Any] = {"id": item["id"], "title": title, "due": due, "depends_on": item["depends_on"],
                           "event_date": None, "issues": [], "citations": {}, "state": "blocked"}
    _cite(docs, item["source"], "source", row)
    issues = row["issues"]
    if event is None:
        row["state"] = "overdue" if due and due < as_of else "pending"
        issues.append("event_" + row["state"])
        return row
    _shape(event, "kind date evidence authority")
    if event["kind"] not in ("satisfied", "waived"):
        raise ValueError("Unsupported closing event")
    day = _date(event["date"])
    row["event_date"] = day
    _cite(docs, event["evidence"], "event", row, day)
    if day > as_of:
        issues.append("future_event")
    if due and day > due:
        issues.append("late_event")
    authority = event["authority"]
    if event["kind"] == "waived":
        if not item["waivable"]:
            issues.append("waiver_not_permitted")
        if authority is None:
            issues.append("waiver_authority_missing")
    if authority is not None:
        _shape(authority, "date evidence")
        delegated = _date(authority["date"])
        _cite(docs, authority["evidence"], "authority", row, delegated)
        if delegated >= day:
            issues.append("authority_not_established_before_event")
    if not issues:
        row["state"] = event["kind"] + "_reported"
    return row


def check(payload: dict[str, Any]) -> dict[str, Any]:
    """Reconcile one selected snapshot. A clear result never authorises completion."""
    if payload == {"action": "example"}:
        return _example()
    _shape(payload, "action as_of documents conditions")
    if payload["action"] != "review":
        raise ValueError("Use action review")
    as_of = _date(payload["as_of"])
    docs = _index(payload["documents"], "id version text")
    for doc in docs.values():
        _id(doc["version"])
        if not isinstance(doc["text"], str) or len(doc["text"]) > 100000 or "\x00" in doc["text"]:
            raise ValueError("Expected document text up to 100,000 characters")
    if sum(len(doc["text"]) for doc in docs.values()) > 500000:
        raise ValueError("Combined text limit exceeded")
    items = _index(payload["conditions"], "id title source depends_on due waivable event")
    rows = {}
    graph: TopologicalSorter[str] = TopologicalSorter()
    for key, item in items.items():
        deps = item["depends_on"]
        if (not isinstance(deps, list) or len(deps) > 100 or len({_id(d) for d in deps}) != len(deps)):
            raise ValueError("Expected distinct dependency IDs")
        graph.add(key, *deps)
        rows[key] = _review(item, docs, as_of)
    try:
        order = list(graph.static_order())
    except CycleError:
        order = []
        for row in rows.values():
            row["issues"].append("dependency_graph_cycle")
            row["state"] = "blocked"
    for key in order:
        if key not in rows:
            continue
        row = rows[key]
        for dep in row["depends_on"]:
            prior = rows.get(dep)
            if prior is None or prior["issues"]:
                row["issues"].append("unresolved_dependency:" + dep)
            elif row["event_date"] and prior["event_date"] >= row["event_date"]:
                row["issues"].append("dependency_order_unproven:" + dep)
        if row["issues"] and row["event_date"]:
            row["state"] = "blocked"
    blockers = [key + ": " + issue for key, row in rows.items() for issue in row["issues"]]
    if not rows:
        blockers.append("no_conditions")
    return {"status": "blocked" if blockers else "ok", "as_of": as_of, "rows": list(rows.values()),
            "blockers": blockers, "human_approval_required": True, "external_action_authorised": False,
            "draft_only": True, "note": "Supplied dates, dependencies and quotations only. Verify scope, capacity, "
            "authority and legal effect independently. No signing, waiver or closing is authorised."}
