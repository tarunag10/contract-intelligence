"""Offline matter workbench records with separated statuses."""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

from .validation import load_json_file_strict, validate_request

ISSUE_STATUSES = ("open", "proposed", "accepted", "withdrawn", "closed", "risk_accepted")
LIFECYCLE_STATUSES = (
    "requested",
    "received",
    "reviewed",
    "accepted",
    "approved",
    "signed",
    "served",
    "effective",
    "waived",
    "completed",
)
RISK_VALUES = ("R0", "R1", "R2", "R3", "R4")


def init_workbench(matter_path: str | Path, output_path: str | Path) -> dict[str, Any]:
    request = load_json_file_strict(matter_path)
    errors = validate_request(request)
    if errors:
        raise ValueError("; ".join(errors))
    output = Path(output_path)
    if output.exists():
        raise FileExistsError(f"output already exists: {output}")
    record = {
        "schema_version": 1,
        "record_type": "contract-intelligence-workbench",
        "matter_id": request["matter_id"],
        "scope": request["scope"],
        "jurisdiction": request["jurisdiction"],
        "as_of": request["as_of"],
        "synthetic": request["synthetic"],
        "task": request["task"],
        "documents": [
            {"document_id": d["document_id"], "state": d["state"], "text": d["text"], "lifecycle_status": "requested"}
            for d in request["documents"]
        ],
        "issues": [],
        "decisions": [],
        "authorities": [],
        "event_log": [
            {"event": "workbench_initialised", "status": "draft_only", "note": "No external action or approval."}
        ],
        "human_approval_required": True,
        "external_action_authorised": False,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8") as stream:
        json.dump(record, stream, indent=2)
        stream.write("\n")
    return record


def load_workbench(path: str | Path) -> dict[str, Any]:
    record = load_json_file_strict(path)
    if not isinstance(record, dict) or record.get("record_type") != "contract-intelligence-workbench":
        raise ValueError("not a contract-intelligence workbench record")
    return record


def save_workbench(record: dict[str, Any], path: str | Path) -> None:
    target = Path(path)
    temp = target.with_suffix(target.suffix + ".tmp")
    temp.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    temp.replace(target)


def set_lifecycle_status(record_path: str | Path, document_id: str, status: str) -> dict[str, Any]:
    if status not in LIFECYCLE_STATUSES:
        raise ValueError(f"status must be one of: {', '.join(LIFECYCLE_STATUSES)}")
    record = load_workbench(record_path)
    for doc in record["documents"]:
        if doc.get("document_id") == document_id:
            doc["lifecycle_status"] = status
            record.setdefault("event_log", []).append(
                {"event": "document_status_changed", "document_id": document_id, "status": status, "note": "Recorded status only; no external action."}
            )
            save_workbench(record, record_path)
            return record
    raise ValueError(f"document_id not found: {document_id}")


def add_issue(
    record_path: str | Path,
    *,
    key: str,
    document_id: str,
    locator: str,
    risk: str,
    summary: str,
    status: str = "open",
) -> dict[str, Any]:
    if not all(isinstance(v, str) and v.strip() for v in (key, document_id, locator, risk, summary)):
        raise ValueError("key, document_id, locator, risk and summary must be non-empty strings")
    if risk not in RISK_VALUES:
        raise ValueError(f"risk must be one of: {', '.join(RISK_VALUES)}")
    if status not in ISSUE_STATUSES:
        raise ValueError(f"status must be one of: {', '.join(ISSUE_STATUSES)}")
    record = load_workbench(record_path)
    doc = next((d for d in record["documents"] if d.get("document_id") == document_id), None)
    if doc is None:
        raise ValueError(f"document_id not found: {document_id}")
    if locator.startswith("quote:"):
        quote = locator[len("quote:"):]
        if not quote or len(quote) > 500:
            raise ValueError("quote locator must be 1 to 500 characters")
        if doc.get("state") != "available" or quote not in doc.get("text", ""):
            raise ValueError("quote is not an exact substring of an available document")
    elif locator != "document":
        raise ValueError("locator must be 'document' or 'quote:<exact substring>'")
    issue_id = f"ISS-{len(record['issues']) + 1:03d}"
    issue = {
        "id": issue_id,
        "key": key,
        "document_id": document_id,
        "locator": locator,
        "risk": risk,
        "summary": summary,
        "status": status,
        "human_review_required": True,
    }
    record["issues"].append(issue)
    save_workbench(record, record_path)
    return issue


def update_issue_status(record_path: str | Path, issue_id: str, status: str, note: str | None = None) -> dict[str, Any]:
    if status not in ISSUE_STATUSES:
        raise ValueError(f"status must be one of: {', '.join(ISSUE_STATUSES)}")
    record = load_workbench(record_path)
    for issue in record["issues"]:
        if issue.get("id") == issue_id:
            issue["status"] = status
            record.setdefault("event_log", []).append(
                {"event": "issue_status_changed", "issue_id": issue_id, "status": status, "note": note or "", "recorded_on": date.today().isoformat()}
            )
            save_workbench(record, record_path)
            return issue
    raise ValueError(f"issue not found: {issue_id}")
