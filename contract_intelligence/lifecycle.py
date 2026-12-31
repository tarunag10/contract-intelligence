"""One fictional matter per revision, with separately evidenced checkpoints."""
from __future__ import annotations

from typing import Any

from .closing import check
from .executed import reconcile
from .obligations import calculate
from .workspace_service import _check, _current, _label


def example() -> dict[str, Any]:
    execution = reconcile({"action": "example"})
    closing = check({"action": "example"})
    operative = reconcile(execution)["operative"]
    receipt = "Invoice received on 2027-05-01."
    evidence = execution["execution"]["evidence"]
    register = next(doc for doc in execution["documents"] if doc["id"] == evidence["id"])
    duty = {"id": "invoice", "title": "Pay undisputed invoice", "owner": "Accounts lead",
            "source": {"id": operative["id"], "version": operative["version"], "quote": operative["text"].splitlines()[1]},
            "execution_source": {key: evidence[key] for key in ("id", "version", "quote")},
            "trigger_source": {"id": "ledger", "version": "v1", "quote": receipt}, "trigger": "2027-05-01",
            "basis": "calendar", "offset": 21, "reminder_days": 7}
    return {"action": "review", "as_of": "2027-05-16", "instruments": execution["documents"],
            "execution": execution["execution"], "conditions": closing["conditions"],
            "evidence": [dict(register), {"id": "ledger", "version": "v1", "text": receipt}, *closing["documents"]],
            "obligations": [duty]}


def review(payload: dict[str, Any]) -> dict[str, Any]:
    if payload == {"action": "example"}:
        return example()
    if (not isinstance(payload, dict) or set(payload) != set("action as_of instruments execution conditions evidence obligations".split())
            or payload["action"] != "review" or not isinstance(payload["evidence"], list)
            or not isinstance(payload["instruments"], list)):
        raise ValueError("Supply a lifecycle review request")
    base = {"action": "review", "as_of": payload["as_of"]}
    result = reconcile({**base, "execution": payload["execution"], "documents": payload["instruments"]})
    current = result["operative"]
    blockers = ["Execution · " + b for b in result["blockers"]]
    sections = {"execution": result}
    if not isinstance(payload["obligations"], list) or not isinstance(payload["conditions"], list):
        raise ValueError("Expected lists of obligations and conditions")
    if current:
        docs = [current, *payload["evidence"]]
        for doc in payload["evidence"]:
            if not isinstance(doc, dict) or any(isinstance(d, dict) and doc.get("id") == d.get("id")
                                                and doc != d for d in payload["instruments"]):
                raise ValueError("Conflicting evidence or obsolete version")
        proofs = [{key: row["evidence"][key] for key in ("id", "version", "quote")}
                  for row in result["rows"] if row["state"] == "applied"]
        for duty in payload["obligations"]:
            if not isinstance(duty, dict) or not isinstance(duty.get("source"), dict) or duty["source"].get("id") != current["id"]:
                raise ValueError("Each duty must cite the current instrument")
            if duty.get("execution_source") not in proofs:
                raise ValueError("Unrecognised execution register statement")
        for key, fn in (("conditions", check), ("obligations", calculate)):
            section = fn({**base, "documents": docs, key: payload[key]})
            sections[key] = section
            blockers.extend(key + " · " + b for b in section["blockers"])
    else:
        blockers.append("No operative text. Dates and conditions withheld.")
    return {"status": "blocked" if blockers else "draft", "as_of": payload["as_of"], "blockers": blockers,
            **sections, "draft_only": True, "human_approval_required": True, "external_action_authorised": False}


def dated(payload):
    if not isinstance(payload["request"], dict) or payload["request"].get("action") != "review":
        raise ValueError("Expected review input")
    return dict(payload["request"], as_of=payload["as_of"])


def preview(payload):
    if set(payload) != {"request", "as_of"}:
        raise ValueError("Expected request and assessment date")
    return review(dated(payload))


def save(store, payload, key=None):
    actor = _check(payload, {"actor", "request", "as_of", "revision" if key else "title"})
    if key and _current(store, key, payload["revision"]).get("kind") != "lifecycle":
        raise ValueError("Wrong matter type")
    req = dated(payload)
    data = {"kind": "lifecycle", "request": req, "report": review(req)}
    if key:
        return store.append(key, payload["revision"], data, actor)
    return store.create(_label(payload["title"], 160), data, actor)


def portfolio(store, scope):
    rows = []
    for key in [scope] if scope else [m["id"] for m in store.list_matters()]:
        row = store.get(key)
        if row["data"].get("kind") != "lifecycle":
            continue
        report = row["data"]["report"]
        dates = []
        for section in ("conditions", "obligations"):
            for entry in report.get(section, {}).get("rows", []):
                if entry["state"] in ("completion_recorded", "satisfied_reported", "waived_reported"):
                    continue
                dates.append(dict(title=entry["title"], owner=entry.get("owner"), state=entry["state"],
                                  due=entry.get("due_date", entry.get("due")), reminder=entry.get("reminder_date")))
        dates.sort(key=lambda item: item["due"] or "")
        rows.append(dict(id=key, title=row["title"], revision=row["revision"], as_of=report["as_of"],
                         status=report["status"], blockers=report["blockers"], dates=dates))
    return sorted(rows, key=lambda item: min((d["due"] or "" for d in item["dates"]), default="9999-12-31"))
