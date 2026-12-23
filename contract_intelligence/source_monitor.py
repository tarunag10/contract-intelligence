"""Offline batch drift checks. Inputs and baseline pins are supplied by the caller."""
from __future__ import annotations

import re
from typing import Any

from .authority_currentness import _parse_strict_date
from .jurisdiction import MODULES, _impact
from .source_review import review

_PIN_FIELDS = {"source_sha256", "fingerprint"}


def _example() -> dict[str, Any]:
    expected = ["england-wales", "singapore"]
    pins = {}
    records = {}
    for key in expected:
        # Fictional controls only. Never generate replacement pins for user records.
        record = review({"action": "example"})
        record["id"] = key
        record["source"].update(url=MODULES[key]["url"], pinpoint=MODULES[key]["pinpoint"])
        record["review"]["fingerprint"] = review(record)["fingerprint"]
        checked = review(record)
        pins[key] = {field: checked[field] for field in sorted(_PIN_FIELDS)}
        records[key] = record
    return {"action": "watch", "as_of": "2027-04-02", "expected": expected, "pins": pins, "records": records}


def _check(payload: dict[str, Any], key: str) -> dict[str, Any]:
    alerts: list[str] = []
    row: dict[str, Any] = {"id": key, "impact": _impact(key), "event": "unknown", "blockers": alerts,
                           "source_sha256": None, "fingerprint": None}
    pin = payload["pins"].get(key)
    if key not in payload["pins"]:
        alerts.append("missing_pin")
    elif (not isinstance(pin, dict) or set(pin) != _PIN_FIELDS
          or any(not isinstance(v, str) or not re.fullmatch("[0-9a-f]{64}", v) for v in pin.values())):
        alerts.append("invalid_pin")
        pin = None

    record = payload["records"].get(key)
    if key not in payload["records"]:
        alerts.append("missing_record")
    elif not isinstance(record, dict) or record.get("action") != "review":
        alerts.append("invalid_record")
    elif record.get("id") != key:
        alerts.append("module_mismatch")
    else:
        try:
            recorded = _parse_strict_date(record.get("as_of"), "as_of")
            if recorded.isoformat() > payload["as_of"]:
                alerts.append("future_record")
            # Check age at the batch cutoff even if the supplied record was evaluated earlier.
            result = review(dict(record, as_of=payload["as_of"]))
        except ValueError:
            alerts.append("invalid_record")
        else:
            alerts.extend(result["blockers"])
            row.update(source_sha256=result["source_sha256"], fingerprint=result["fingerprint"],
                       source_status=result["source_status"], recorded_as_of=record["as_of"],
                       previous_sha256=result["previous_sha256"])
            if pin:
                changed = pin["source_sha256"] != result["source_sha256"]
                if changed:
                    alerts.append("source_changed")
                    if pin["source_sha256"] != result["previous_sha256"]:
                        alerts.append("predecessor_not_pinned")
                    else:
                        row["event"] = result["change"]["event"]
                        row["changed_fields"] = result["change"].get("changed_fields", [])
                else:
                    row["event"] = "unchanged"
                if pin["fingerprint"] != result["fingerprint"]:
                    alerts.append("review_changed")
    row["status"] = "blocked" if alerts else "unchanged"
    return row


def watch(payload: dict[str, Any]) -> dict[str, Any]:
    """Report missing, inconsistent or changed evidence without fetching or promoting it."""
    if payload == {"action": "example"}:
        return _example()
    if (not isinstance(payload, dict) or set(payload) != {"action", "as_of", "expected", "pins", "records"}
            or payload["action"] != "watch"):
        raise ValueError("Supply watch, as_of, expected, pins and records only")
    _parse_strict_date(payload["as_of"], "as_of")
    expected = payload["expected"]
    if (not isinstance(expected, list) or not 1 <= len(expected) <= len(MODULES)
            or any(not isinstance(k, str) or k not in MODULES for k in expected)
            or len(expected) != len(set(expected))):
        raise ValueError("Expected unique registered jurisdiction IDs")
    for name in ("pins", "records"):
        if not isinstance(payload[name], dict) or not payload[name].keys() <= set(expected):
            raise ValueError("Map only expected jurisdiction IDs to records and pins")
    rows = [_check(payload, key) for key in expected]
    blockers = [f"{row['id']}: {alert}" for row in rows for alert in row["blockers"]]
    impact = {field: sorted({value for row in rows if row["blockers"] for value in row["impact"][field]})
              for field in ("candidate_forms", "candidate_clauses")}
    return {"status": "blocked" if blockers else "unchanged", "rows": rows, "blockers": blockers,
            "as_of": payload["as_of"], "impact": impact, "automatic_updates": False,
            "current_law_verified": False, "legal_approval": False, "human_approval_required": True,
            "external_action_authorised": False, "draft_only": True,
            "limitation": "Supplied evidence and pins only. No network retrieval, legal clearance or automatic changes."}
