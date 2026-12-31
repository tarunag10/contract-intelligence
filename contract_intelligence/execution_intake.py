"""Prepare one draft-to-execution comparison from a supplied register statement."""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import re
from typing import Any

from .executed import reconcile
from .services_workflow import FLAGS

_FIELDS = {"id", "baseline_version", "baseline_text", "executed_version", "executed_text", "executed_on",
           "effective_on", "as_of", "register_id", "register_version", "register_statement", "action", "changes"}


def _example() -> dict[str, Any]:
    # Deliberately fixed evidence, independent of any changed inputs.
    return {
        "action": "prepare", "id": "MSA", "baseline_version": "proposal", "executed_version": "signed",
        "baseline_text": "1.1 The framework governs support services.\n4.1 The Customer shall pay undisputed invoices within 45 days of receipt.",
        "executed_text": "1.1 The framework governs support services.\n4.1 The Customer shall pay undisputed invoices within 30 days of receipt.",
        "executed_on": "2027-01-02", "effective_on": "2027-01-05", "as_of": "2027-01-05",
        "register_id": "REGISTER", "register_version": "v1",
        "register_statement": "Execution recorded for MSA signed (addb0b182c2bd009899e8c39ca5d091b29ddfa3dbc41f8ed4fcf97d78e0e522a) "
                              "on 2027-01-02. Effective from 2027-01-05.",
        "changes": [{"before": "within 45 days of receipt.", "after": "within 30 days of receipt."}],
    }


def _hash(text: str) -> str:
    return sha256(text.encode("utf-8")).hexdigest()


def prepare(payload: dict[str, Any]) -> dict[str, Any]:
    """Return the reusable executed request only after a consistent declared replay."""
    if payload == {"action": "example"}:
        return _example()
    if (not isinstance(payload, dict) or not _FIELDS <= payload.keys() <= _FIELDS | {"baseline_sha256"}
            or payload["action"] != "prepare" or any(not isinstance(payload[key], str) for key in _FIELDS - {"changes"})):
        raise ValueError("Use action prepare and the single-instrument execution fields")
    name, register = payload["id"], payload["register_id"]
    if name == register:
        raise ValueError("Use a separate execution register ID")
    baseline, signed, statement = payload["baseline_text"], payload["executed_text"], payload["register_statement"]
    if len(baseline) + len(signed) + len(statement) > 2_000_000 or len(statement) > 500:
        raise ValueError("Execution sources or register statement exceed supported sizes")
    expected = payload.get("baseline_sha256", _hash(baseline))
    if not isinstance(expected, str) or not re.fullmatch("[0-9a-f]{64}", expected):
        raise ValueError("Use a lowercase SHA-256 digest for the baseline")
    baseline_version, executed_version = payload["baseline_version"], payload["executed_version"]
    register_version = payload["register_version"]
    request = {
        "action": "review", "as_of": payload["as_of"],
        "documents": [
            {"id": name, "version": baseline_version, "text": baseline},
            {"id": name, "version": executed_version, "text": signed},
            {"id": register, "version": register_version, "text": statement},
        ],
        "execution": {
            "id": name, "baseline_version": baseline_version, "baseline_sha256": expected,
            "version": executed_version, "sha256": _hash(signed),
            "executed_on": payload["executed_on"], "effective_on": payload["effective_on"],
            "changes": payload["changes"], "amendments": [],
            "evidence": {"id": register, "version": register_version, "sha256": _hash(statement), "quote": statement},
        },
    }
    report = reconcile(request)
    return {"status": report["status"], "readiness": report["readiness"], "blockers": list(report["blockers"]),
            "request": None if report["blockers"] else deepcopy(request), "report": report,
            "baseline_digest_supplied": "baseline_sha256" in payload, "execution_authenticated": False,
            "legal_effect_verified": False, **FLAGS}
