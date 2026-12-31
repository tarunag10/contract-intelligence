"""One-command fictional NDA proof-of-work workflow.

This module connects supplied intake files, extracted text, deterministic checks,
a cited issue register, draft-edit verification, comparison, draft export, a
local review payload and a handover record. It never modifies source files and
never takes or authorises an external action. Supplied analysis is kept
separate from computed checks and is never treated as verified legal advice.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
from datetime import date
from pathlib import Path
from typing import Any

from .chronology import build_chronology
from .compare import compare_documents
from .completeness import check_completeness
from .cross_border import route_cross_border
from .cross_references import resolve_references
from .extract import extract_document
from .issue_precedence import resolve_issues
from .quote_verifier import verify_quotes
from .report_export import export_report
from .review_ui import DECISIONS, build_review_html
from .readiness import BLOCKED, DRAFT
from .validation import load_json_file_strict

DRAFT_FLAGS = {
    "human_approval_required": True,
    "external_action_authorised": False,
    "draft_only": True,
}
SUPPLIED_ORIGIN = "supplied_analysis_not_computed"
COMPUTED_ORIGIN = "computed_check"
REQUIRED_ROLES = ("agreement", "notices_schedule")
MAX_ANALYSIS_BYTES = 1_000_000
MAX_QUOTE_LENGTH = 500
RISK_VALUES = ("R0", "R1", "R2", "R3", "R4")
REPORT_FORMATS = {"md": "Markdown", "html": "HTML", "json": "JSON"}
INPUT_KEYS = {
    "matter_id",
    "jurisdiction",
    "as_of",
    "synthetic",
    "task",
    "baseline_document_id",
    "proposed_document_id",
    "documents",
    "analysis_files",
}
DOCUMENT_KEYS = {"id", "role", "version", "path", "expected_sha256", "title", "date"}
ANALYSIS_KEYS = {"recipient_brief", "discloser_counterproposal"}
NOTE = (
    "Draft proof of work only. Software checks and supplied analysis are not legal approval. "
    "No file was signed, sent, served, filed, terminated, waived, admitted, settled, paid or approved."
)
LIMITATIONS = (
    "Source text and records are supplied by the caller; file hashes and quote checks do not authenticate a signatory or legal effect.",
    "The completeness and reference checks are keyword and text checks only.",
    "Supplied recipient and discloser analysis remains unverified negotiation material.",
    "Current law must be checked at point of use and a qualified solicitor remains responsible.",
)
REREVIEW_LIMITATIONS = (
    "Reopening depends only on exact clause text and exact quote or linked wording presence; it is not a legal assessment.",
    "Carried-forward review decisions remain draft-only and are never treated as approval to sign, send or rely on wording.",
    "Only supplied previous-run issues and local review records are carried forward; no decision is approved or taken.",
)


def _load_json_bounded(path: Path, label: str) -> Any:
    if not path.is_file():
        raise ValueError(f"{label} does not exist: {path.name}")
    size = path.stat().st_size
    if size > MAX_ANALYSIS_BYTES:
        raise ValueError(f"{label} exceeds the {MAX_ANALYSIS_BYTES} byte limit")
    return load_json_file_strict(path)


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path) -> str | None:
    if not path.is_file():
        return None
    return _sha256_bytes(path.read_bytes())


def _is_nonempty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _is_sha256(value: Any) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def _is_iso_date(value: Any) -> bool:
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _resolve_relative(root: Path, relative: Any, field: str) -> Path:
    if not _is_nonempty_str(relative):
        raise ValueError(f"{field} must be a non-empty relative path")
    raw = Path(str(relative))
    if raw.is_absolute() or ".." in raw.parts:
        raise ValueError(f"{field} must be relative and stay within the source root")
    target = (root / raw).resolve()
    if not target.is_relative_to(root):
        raise ValueError(f"{field} escapes the source root")
    return target


def _check_unknown_keys(item: dict[str, Any], allowed: set[str], context: str) -> None:
    unknown = sorted(set(item) - allowed)
    if unknown:
        raise ValueError(f"{context} has unknown keys: {', '.join(unknown)}")


def _validate_input(payload: Any) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise ValueError("workflow input must be a JSON object")
    _check_unknown_keys(payload, INPUT_KEYS, "workflow input")
    for key in ("matter_id", "jurisdiction", "task"):
        if not _is_nonempty_str(payload.get(key)):
            raise ValueError(f"{key} must be a non-empty string")
    if not _is_iso_date(payload.get("as_of")):
        raise ValueError("as_of must be an ISO date YYYY-MM-DD")
    if not isinstance(payload.get("synthetic"), bool):
        raise ValueError("synthetic must be a boolean")
    documents = payload.get("documents")
    if not isinstance(documents, list) or not documents:
        raise ValueError("documents must be a non-empty list")
    seen_ids: set[str] = set()
    for index, item in enumerate(documents):
        if not isinstance(item, dict):
            raise ValueError(f"documents[{index}] must be an object")
        _check_unknown_keys(item, DOCUMENT_KEYS, f"documents[{index}]")
        for key in ("id", "role", "version", "path"):
            if not _is_nonempty_str(item.get(key)):
                raise ValueError(f"documents[{index}].{key} must be a non-empty string")
        doc_id = item["id"]
        if doc_id in seen_ids:
            raise ValueError(f"duplicate document id: {doc_id}")
        seen_ids.add(doc_id)
        if not _is_sha256(item.get("expected_sha256")):
            raise ValueError(f"documents[{index}].expected_sha256 must be 64 lowercase hex characters")
        if "title" in item and not _is_nonempty_str(item["title"]):
            raise ValueError(f"documents[{index}].title must be a non-empty string")
        if "date" in item and not _is_iso_date(item["date"]):
            raise ValueError(f"documents[{index}].date must be an ISO date YYYY-MM-DD")
    baseline = payload.get("baseline_document_id")
    proposed = payload.get("proposed_document_id")
    if not _is_nonempty_str(baseline) or baseline not in seen_ids:
        raise ValueError("baseline_document_id must identify a supplied document")
    if not _is_nonempty_str(proposed) or proposed not in seen_ids:
        raise ValueError("proposed_document_id must identify a supplied document")
    if baseline == proposed:
        raise ValueError("baseline_document_id and proposed_document_id must differ")
    analysis_files = payload.get("analysis_files")
    if not isinstance(analysis_files, dict):
        raise ValueError("analysis_files must be an object")
    _check_unknown_keys(analysis_files, ANALYSIS_KEYS, "analysis_files")
    for key in sorted(ANALYSIS_KEYS):
        if not _is_nonempty_str(analysis_files.get(key)):
            raise ValueError(f"analysis_files.{key} must be a non-empty relative path")
    return payload


def _validate_recipient_brief(payload: Any, document_ids: set[str]) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise ValueError("recipient brief must be a JSON object")
    _check_unknown_keys(
        payload,
        {"prepared_by", "origin", "note", "issues", "changes", "decisions"},
        "recipient brief",
    )
    if not _is_nonempty_str(payload.get("prepared_by")):
        raise ValueError("recipient brief prepared_by must be a non-empty string")
    if payload.get("origin") != SUPPLIED_ORIGIN:
        raise ValueError(f"recipient brief origin must be {SUPPLIED_ORIGIN}")
    for key in ("issues", "changes", "decisions"):
        if not isinstance(payload.get(key), list):
            raise ValueError(f"recipient brief {key} must be a list")
    change_ids: set[str] = set()
    for index, change in enumerate(payload["changes"]):
        if not isinstance(change, dict):
            raise ValueError(f"recipient brief changes[{index}] must be an object")
        _check_unknown_keys(
            change,
            {"id", "issue_id", "document_id", "locator", "original", "proposed", "reason", "status"},
            f"recipient brief changes[{index}]",
        )
        for key in ("id", "issue_id", "document_id", "locator", "original", "proposed", "reason"):
            if not _is_nonempty_str(change.get(key)):
                raise ValueError(f"recipient brief changes[{index}].{key} must be a non-empty string")
        if change["id"] in change_ids:
            raise ValueError(f"duplicate change id: {change['id']}")
        if change["document_id"] not in document_ids:
            raise ValueError(f"change {change['id']} references unknown document")
        if "status" in change and not _is_nonempty_str(change["status"]):
            raise ValueError(f"recipient brief changes[{index}].status must be a non-empty string")
        change_ids.add(change["id"])
    issue_ids: set[str] = set()
    changes_by_id = {item["id"]: item for item in payload["changes"]}
    for index, issue in enumerate(payload["issues"]):
        if not isinstance(issue, dict):
            raise ValueError(f"recipient brief issues[{index}] must be an object")
        _check_unknown_keys(
            issue,
            {
                "id", "key", "document_id", "locator", "quote", "risk", "status", "summary",
                "rationale", "exposed_party", "owner", "change_id",
            },
            f"recipient brief issues[{index}]",
        )
        for key in ("id", "key", "document_id", "locator", "quote", "risk", "status", "summary", "rationale"):
            if not _is_nonempty_str(issue.get(key)):
                raise ValueError(f"recipient brief issues[{index}].{key} must be a non-empty string")
        if issue["id"] in issue_ids:
            raise ValueError(f"duplicate issue id: {issue['id']}")
        if issue["document_id"] not in document_ids:
            raise ValueError(f"issue {issue['id']} references unknown document")
        if issue["risk"] not in RISK_VALUES:
            raise ValueError(f"issue {issue['id']} risk must be one of: {', '.join(RISK_VALUES)}")
        if len(issue["quote"]) > MAX_QUOTE_LENGTH:
            raise ValueError(f"issue {issue['id']} quote exceeds {MAX_QUOTE_LENGTH} characters")
        if "change_id" in issue:
            if not _is_nonempty_str(issue["change_id"]) or issue["change_id"] not in changes_by_id:
                raise ValueError(f"issue {issue['id']} references unknown change")
            if changes_by_id[issue["change_id"]]["issue_id"] != issue["id"]:
                raise ValueError(f"issue {issue['id']} and change {issue['change_id']} do not match")
        issue_ids.add(issue["id"])
    for index, change in enumerate(payload["changes"]):
        if change["issue_id"] not in issue_ids:
            raise ValueError(f"recipient brief changes[{index}] references unknown issue")
    decision_ids: set[str] = set()
    for index, decision in enumerate(payload["decisions"]):
        if not isinstance(decision, dict):
            raise ValueError(f"recipient brief decisions[{index}] must be an object")
        _check_unknown_keys(
            decision,
            {"id", "issue_id", "change_id", "owner", "status", "note"},
            f"recipient brief decisions[{index}]",
        )
        for key in ("id", "issue_id", "change_id", "owner", "status"):
            if not _is_nonempty_str(decision.get(key)):
                raise ValueError(f"recipient brief decisions[{index}].{key} must be a non-empty string")
        if decision["id"] in decision_ids:
            raise ValueError(f"duplicate decision id: {decision['id']}")
        if decision["issue_id"] not in issue_ids:
            raise ValueError(f"decision {decision['id']} references unknown issue")
        if decision["change_id"] not in changes_by_id:
            raise ValueError(f"decision {decision['id']} references unknown change")
        if changes_by_id[decision["change_id"]]["issue_id"] != decision["issue_id"]:
            raise ValueError(f"decision {decision['id']} does not match its change and issue")
        if "note" in decision and not isinstance(decision["note"], str):
            raise ValueError(f"recipient brief decisions[{index}].note must be a string")
        decision_ids.add(decision["id"])
    if "note" in payload and not isinstance(payload["note"], str):
        raise ValueError("recipient brief note must be a string")
    return payload


def _validate_counterproposal(payload: Any, issue_ids: set[str]) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise ValueError("discloser counterproposal must be a JSON object")
    _check_unknown_keys(payload, {"prepared_by", "origin", "note", "responses"}, "discloser counterproposal")
    if not _is_nonempty_str(payload.get("prepared_by")):
        raise ValueError("discloser counterproposal prepared_by must be a non-empty string")
    if payload.get("origin") != SUPPLIED_ORIGIN:
        raise ValueError(f"discloser counterproposal origin must be {SUPPLIED_ORIGIN}")
    responses = payload.get("responses")
    if not isinstance(responses, list):
        raise ValueError("discloser counterproposal responses must be a list")
    seen: set[str] = set()
    for index, response in enumerate(responses):
        if not isinstance(response, dict):
            raise ValueError(f"discloser counterproposal responses[{index}] must be an object")
        _check_unknown_keys(
            response,
            {"id", "issue_id", "position", "status", "owner", "summary", "proposed_wording", "rationale"},
            f"discloser counterproposal responses[{index}]",
        )
        for key in ("id", "issue_id", "position", "status", "owner", "summary", "rationale"):
            if not _is_nonempty_str(response.get(key)):
                raise ValueError(f"discloser counterproposal responses[{index}].{key} must be a non-empty string")
        if response["id"] in seen:
            raise ValueError(f"duplicate counterproposal response id: {response['id']}")
        if response["issue_id"] not in issue_ids:
            raise ValueError(f"counterproposal response {response['id']} references unknown issue")
        if "proposed_wording" in response and not isinstance(response["proposed_wording"], str):
            raise ValueError(f"counterproposal response {response['id']} proposed_wording must be a string")
        seen.add(response["id"])
    if "note" in payload and not isinstance(payload["note"], str):
        raise ValueError("discloser counterproposal note must be a string")
    return payload


def _extract_documents(
    payload: dict[str, Any],
    source_root: Path,
) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]], list[dict[str, Any]]]:
    inventory: list[dict[str, Any]] = []
    checks_docs: dict[str, dict[str, Any]] = {}
    blockers: list[dict[str, Any]] = []
    for item in payload["documents"]:
        path = _resolve_relative(source_root, item["path"], f"document {item['id']} path")
        entry: dict[str, Any] = {
            "document_id": item["id"],
            "role": item["role"],
            "title": item.get("title", item["id"]),
            "version": item["version"],
            "date": item.get("date"),
            "path": item["path"],
            "expected_sha256": item["expected_sha256"],
            "actual_sha256": None,
            "byte_size": None,
            "state": "available",
            "extraction_status": "not_extracted",
            "flags": [],
            "origin": COMPUTED_ORIGIN,
        }
        extracted_text: str | None = None
        pages: list[dict[str, Any]] | None = None
        if not path.is_file():
            entry["state"] = "missing"
            entry["extraction_status"] = "missing_source"
            entry["flags"].append("source_missing")
            blockers.append(
                {
                    "code": "source_missing",
                    "document_id": item["id"],
                    "message": f"Source file for {item['id']} is missing: {item['path']}",
                }
            )
        else:
            try:
                report = extract_document(path, document_id=item["id"])
                entry["actual_sha256"] = report.get("sha256")
                entry["byte_size"] = report.get("byte_size")
                entry["extraction_status"] = report.get("extraction_status", "candidates_unverified")
                if isinstance(report.get("text"), str):
                    extracted_text = report["text"]
                elif isinstance(report.get("pages"), list):
                    pages = report["pages"]
                    extracted_text = "\n".join(
                        page.get("text", "")
                        for page in pages
                        if isinstance(page, dict) and isinstance(page.get("text"), str)
                    )
                page_flags = [
                    page.get("status")
                    for page in pages or []
                    if isinstance(page, dict) and page.get("status") != "text_extracted_unverified"
                ]
                if page_flags:
                    entry["flags"].append("page_requires_review")
                    blockers.append(
                        {
                            "code": "source_page_requires_review",
                            "document_id": item["id"],
                            "message": f"{item['id']} has {len(page_flags)} extracted page(s) that require review.",
                        }
                    )
            except (OSError, ValueError, UnicodeError, ImportError) as exc:
                entry["state"] = "unreadable"
                entry["extraction_status"] = "extraction_failed"
                entry["flags"].append("extraction_failed")
                blockers.append(
                    {
                        "code": "source_extraction_failed",
                        "document_id": item["id"],
                        "message": f"Extraction failed for {item['id']}: {exc}",
                    }
                )
        if entry["actual_sha256"] is not None:
            hash_matches = entry["actual_sha256"] == item["expected_sha256"]
            entry["hash_matches_expected"] = hash_matches
            if not hash_matches:
                entry["flags"].append("source_hash_mismatch")
                blockers.append(
                    {
                        "code": "source_hash_mismatch",
                        "document_id": item["id"],
                        "message": f"Actual SHA-256 for {item['id']} does not match the supplied expected hash.",
                    }
                )
        else:
            entry["hash_matches_expected"] = None
        inventory.append(entry)
        checks_docs[item["id"]] = {
            "document_id": item["id"],
            "role": item["role"],
            "version": item["version"],
            "title": item.get("title", item["id"]),
            "date": item.get("date"),
            "state": entry["state"],
            "text": extracted_text,
            "pages": pages,
            "path": str(path),
        }
    return inventory, checks_docs, blockers


def _verify_draft_edits(
    changes: list[dict[str, Any]],
    baseline_doc: dict[str, Any] | None,
    proposed_doc: dict[str, Any] | None,
    baseline_id: str,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], bool]:
    baseline_text = baseline_doc.get("text") if isinstance(baseline_doc, dict) else None
    proposed_text = proposed_doc.get("text") if isinstance(proposed_doc, dict) else None
    results: list[dict[str, Any]] = []
    blockers: list[dict[str, Any]] = []
    all_applied = isinstance(baseline_text, str) and isinstance(proposed_text, str)
    expected_text = baseline_text if isinstance(baseline_text, str) else None
    for change in changes:
        flags: list[str] = []
        if not isinstance(baseline_text, str):
            flags.append("baseline_text_unavailable")
        if not isinstance(proposed_text, str):
            flags.append("proposed_text_unavailable")
        if change.get("document_id") != baseline_id:
            flags.append("change_target_not_baseline_version")
        original = change["original"]
        proposed = change["proposed"]
        if original == proposed:
            flags.append("identical_proposal")
        baseline_original = baseline_text.count(original) if isinstance(baseline_text, str) else None
        proposed_proposed = proposed_text.count(proposed) if isinstance(proposed_text, str) else None
        baseline_proposed = baseline_text.count(proposed) if isinstance(baseline_text, str) else None
        proposed_original = proposed_text.count(original) if isinstance(proposed_text, str) else None
        if baseline_original != 1:
            flags.append("original_text_missing_or_ambiguous_in_baseline")
        if proposed_proposed != 1:
            flags.append("proposed_text_missing_or_ambiguous_in_proposed_version")
        if baseline_proposed:
            flags.append("proposed_text_already_present_in_baseline")
        if proposed_original:
            flags.append("original_text_remains_in_proposed_version")
        if expected_text is not None and baseline_original == 1:
            expected_text = expected_text.replace(original, proposed, 1)
        elif expected_text is not None:
            all_applied = False
        verified = not flags
        verification = {
            "origin": COMPUTED_ORIGIN,
            "verified_against_both_versions": verified,
            "flags": flags,
            "baseline_original_occurrences": baseline_original,
            "baseline_proposed_occurrences": baseline_proposed,
            "proposed_original_occurrences": proposed_original,
            "proposed_proposed_occurrences": proposed_proposed,
            "note": "Exact text counts only. Checks wording presence, not legal quality or formatting.",
        }
        item = {
            **change,
            "origin": SUPPLIED_ORIGIN,
            "verification": verification,
            "status": "proposed_draft_verified" if verified else "proposed_draft_verification_failed",
        }
        results.append(item)
        if flags:
            blockers.append(
                {
                    "code": "draft_edit_verification_failed",
                    "change_id": change["id"],
                    "message": f"Change {change['id']} failed edit verification: {', '.join(flags)}.",
                }
            )
    unintended_match: bool | None = None
    if all_applied and expected_text is not None and isinstance(proposed_text, str):
        unintended_match = expected_text == proposed_text
        if not unintended_match:
            blockers.append(
                {
                    "code": "proposed_version_differs_from_intended_edits",
                    "message": "The proposed version differs from the baseline after applying only the supplied draft edits.",
                }
            )
    return results, blockers, bool(unintended_match)


def _extract_clause_block(text: str | None, locator: str) -> dict[str, Any]:
    match = re.search(r"\bclause\s+(\d+(?:\.\d+)*)", locator, re.IGNORECASE)
    if match is None:
        return {"status": "no_clause_locator", "clause": None, "text": None}
    number = match.group(1)
    if not isinstance(text, str):
        return {"status": "unavailable", "clause": number, "text": None}
    block: list[str] = []
    collecting = False
    for line in text.splitlines():
        stripped = line.strip()
        clause_line = re.match(r"^(\d+(?:\.\d+)*)\s+\S", stripped)
        if collecting:
            if clause_line or not stripped:
                break
            block.append(stripped)
        elif clause_line and clause_line.group(1) == number:
            collecting = True
            block.append(stripped)
    if not block:
        return {"status": "not_found", "clause": number, "text": None}
    return {"status": "found", "clause": number, "text": "\n".join(block)}


def _load_previous_run(previous_run: str | Path) -> dict[str, Any]:
    directory = Path(previous_run)
    if not directory.is_dir():
        raise ValueError(f"previous run directory does not exist: {directory}")
    handover_path = directory / "handover.json"
    handover_bytes = handover_path.read_bytes() if handover_path.is_file() else None
    handover = _load_json_bounded(handover_path, "previous run handover")
    if not isinstance(handover, dict):
        raise ValueError("previous run handover must be a JSON object")
    if handover.get("record_type") != "contract-intelligence-nda-workflow-handover":
        raise ValueError("previous run handover has an unexpected record_type")
    if handover.get("schema_version") != 1:
        raise ValueError("previous run handover has an unsupported schema_version")
    if handover.get("external_action_authorised") is not False or handover.get("human_approval_required") is not True:
        raise ValueError("previous run handover flags are invalid")
    draft_edits_doc = _load_json_bounded(directory / "draft-edits.json", "previous run draft edits")
    if not isinstance(draft_edits_doc, dict):
        raise ValueError("previous run draft-edits.json must be a JSON object")
    for key in ("issues", "draft_edits", "unresolved_decisions"):
        if not isinstance(handover.get(key), list):
            raise ValueError(f"previous run handover {key} must be a list")
    previous_ids: set[str] = set()
    for issue in handover["issues"]:
        if not isinstance(issue, dict) or not _is_nonempty_str(issue.get("id")):
            raise ValueError("previous run handover contains an invalid issue")
        if issue["id"] in previous_ids:
            raise ValueError(f"previous run handover contains duplicate issue id: {issue['id']}")
        previous_ids.add(issue["id"])
    previous_proposed_id = draft_edits_doc.get("proposed_document_id")
    previous_baseline_id = draft_edits_doc.get("baseline_document_id")
    if not _is_nonempty_str(previous_proposed_id) or not _is_nonempty_str(previous_baseline_id):
        raise ValueError("previous run draft-edits.json is missing document identifiers")
    source_check = handover.get("source_hash_check")
    if not isinstance(source_check, dict) or not isinstance(source_check.get("documents"), list):
        raise ValueError("previous run handover is missing source hash records")
    docs_by_id = {
        item.get("document_id"): item
        for item in source_check["documents"]
        if isinstance(item, dict) and isinstance(item.get("document_id"), str)
    }
    previous_proposed = docs_by_id.get(previous_proposed_id)
    if not isinstance(previous_proposed, dict):
        raise ValueError("previous run handover is missing the proposed document hash")
    proposed_sha = previous_proposed.get("before_sha256") or previous_proposed.get("after_sha256")
    if not _is_sha256(proposed_sha):
        raise ValueError("previous run handover has an invalid proposed document hash")
    return {
        "handover": handover,
        "handover_sha256": _sha256_bytes(handover_bytes) if handover_bytes is not None else None,
        "matter_id": handover.get("matter_id"),
        "status": handover.get("status"),
        "baseline_document_id": previous_baseline_id,
        "proposed_document_id": previous_proposed_id,
        "proposed_sha256": proposed_sha,
        "issues": handover["issues"],
        "draft_edits": handover["draft_edits"],
        "unresolved_decisions": handover["unresolved_decisions"],
    }


def _load_review_records(
    paths: list[Path],
    matter_id: str,
    previous_issue_ids: set[str],
    blockers: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for path in paths:
        record = _load_json_bounded(path, "review record")
        if not isinstance(record, dict):
            raise ValueError(f"review record must be a JSON object: {path.name}")
        if record.get("record_type") != "contract-intelligence-draft-review-record":
            raise ValueError(f"review record has an unexpected record_type: {path.name}")
        if record.get("external_action_authorised") is not False or record.get("human_approval_required") is not True:
            raise ValueError(f"review record flags are invalid: {path.name}")
        decision = record.get("decision")
        if not isinstance(decision, str) or decision not in DECISIONS:
            raise ValueError(f"review record decision is invalid: {path.name}")
        finding_id = record.get("finding_id")
        if not isinstance(finding_id, str) or not finding_id.strip():
            raise ValueError(f"review record finding_id is invalid: {path.name}")
        finding_id = finding_id.strip()
        note = record.get("note", "")
        if not isinstance(note, str):
            raise ValueError(f"review record note must be a string: {path.name}")
        reviewer = record.get("reviewer")
        if reviewer is not None and not _is_nonempty_str(reviewer):
            raise ValueError(f"review record reviewer must be null or a non-empty string: {path.name}")
        entry = {
            "finding_id": finding_id,
            "decision": decision,
            "note": note,
            "reviewer": reviewer,
            "source_file": path.name,
            "record_matter_id": record.get("matter_id"),
            "origin": SUPPLIED_ORIGIN,
        }
        if record.get("matter_id") != matter_id:
            blockers.append(
                {
                    "code": "review_record_matter_mismatch",
                    "issue_id": finding_id,
                    "message": f"Review record {path.name} belongs to a different matter and was not carried forward.",
                }
            )
            continue
        if finding_id not in previous_issue_ids:
            blockers.append(
                {
                    "code": "review_record_unknown_finding",
                    "issue_id": finding_id,
                    "message": f"Review record {path.name} refers to a finding that is not in the previous run issues.",
                }
            )
            continue
        grouped.setdefault(finding_id, []).append(entry)
    decisions_by_issue: dict[str, dict[str, Any]] = {}
    for finding_id, entries in grouped.items():
        distinct = sorted({entry["decision"] for entry in entries})
        if len(distinct) > 1:
            blockers.append(
                {
                    "code": "conflicting_review_decisions",
                    "issue_id": finding_id,
                    "message": (
                        f"Review records for issue {finding_id} conflict: {', '.join(distinct)}. "
                        "They require fresh human review."
                    ),
                }
            )
            decisions_by_issue[finding_id] = {
                "finding_id": finding_id,
                "decision": None,
                "conflict": True,
                "conflicting_decisions": distinct,
                "records": entries,
                "reviewer": None,
                "note": "",
                "source_file": ", ".join(entry["source_file"] for entry in entries),
                "origin": SUPPLIED_ORIGIN,
            }
        else:
            chosen = entries[-1]
            decisions_by_issue[finding_id] = {
                "finding_id": finding_id,
                "decision": chosen["decision"],
                "conflict": False,
                "conflicting_decisions": [],
                "records": entries,
                "record_count": len(entries),
                "reviewer": chosen["reviewer"],
                "note": chosen["note"],
                "source_file": chosen["source_file"],
                "origin": SUPPLIED_ORIGIN,
            }
    return [entry for entries in grouped.values() for entry in entries], decisions_by_issue


def _evaluate_previous_issue(
    issue: dict[str, Any],
    previous_changes: list[dict[str, Any]],
    baseline_text: str | None,
    proposed_text: str | None,
    decisions_by_issue: dict[str, dict[str, Any]],
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    locator = str(issue.get("locator") or "")
    baseline_clause = _extract_clause_block(baseline_text, locator)
    proposed_clause = _extract_clause_block(proposed_text, locator)
    reasons: list[str] = []
    reopened = False
    clause_check = {
        "locator": locator,
        "clause": baseline_clause.get("clause") or proposed_clause.get("clause"),
        "baseline_status": baseline_clause["status"],
        "proposed_status": proposed_clause["status"],
        "status": "unavailable",
    }
    if baseline_text is None or proposed_text is None:
        reopened = True
        reasons.append("current_version_unavailable")
    elif baseline_clause["status"] == "no_clause_locator":
        clause_check["status"] = "no_clause_locator"
    elif baseline_clause["status"] != "found" or proposed_clause["status"] != "found":
        clause_check["status"] = "not_found"
        reopened = True
        reasons.append("clause_not_located")
    elif baseline_clause["text"] != proposed_clause["text"]:
        clause_check["status"] = "changed"
        reopened = True
        reasons.append("clause_changed")
    else:
        clause_check["status"] = "unchanged"
    linked = next((change for change in previous_changes if change.get("issue_id") == issue.get("id")), None)
    checked_field: str | None = None
    occurrences: int | None = None
    if baseline_text is not None:
        if linked is not None:
            checked_field = "linked_change_proposed_wording"
            needle = linked.get("proposed")
        else:
            checked_field = "quote"
            needle = issue.get("quote")
        if isinstance(needle, str) and needle:
            occurrences = baseline_text.count(needle)
            if occurrences != 1:
                reopened = True
                reasons.append(
                    "linked_change_wording_missing_or_ambiguous"
                    if linked is not None
                    else "quote_missing_or_ambiguous_in_new_baseline"
                )
        else:
            reopened = True
            reasons.append("evidence_text_unavailable")
    if not reopened:
        if clause_check["status"] == "unchanged":
            reasons.append("clause_unchanged_and_evidence_matches")
        elif linked is not None:
            reasons.append("linked_change_present_in_new_baseline")
        else:
            reasons.append("quote_present_in_new_baseline")
    decision = decisions_by_issue.get(str(issue.get("id")))
    decision_entry: dict[str, Any] | None = None
    if decision is not None:
        decision_entry = {
            "finding_id": decision["finding_id"],
            "decision": decision.get("decision"),
            "reviewer": decision.get("reviewer"),
            "note": decision.get("note", ""),
            "source_file": decision.get("source_file"),
            "record_count": decision.get("record_count", len(decision.get("records", []))),
            "origin": SUPPLIED_ORIGIN,
        }
        if decision.get("conflict"):
            decision_entry.update(
                {
                    "status": "conflict_requires_review",
                    "conflicting_decisions": decision.get("conflicting_decisions", []),
                    "reason": "conflicting_review_records",
                }
            )
        elif reopened:
            decision_entry.update(
                {
                    "status": "reopened_requires_review",
                    "reason": "issue_reopened",
                    "issue_reasons": list(reasons),
                }
            )
        else:
            decision_entry.update(
                {"status": "carried_forward", "reason": "clause_unchanged_and_evidence_matches"}
            )
    audit = {
        "issue_id": issue.get("id"),
        "key": issue.get("key"),
        "locator": locator,
        "previous_document_id": issue.get("document_id"),
        "origin": SUPPLIED_ORIGIN,
        "status": "reopened" if reopened else "carried_forward",
        "reopened": reopened,
        "reasons": reasons,
        "clause_check": clause_check,
        "evidence_check": {
            "checked": checked_field,
            "occurrences_in_new_baseline": occurrences,
        },
        "decision": decision_entry,
    }
    return audit, decision_entry


def _blocker_findings(blockers: list[dict[str, Any]]) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    missing_codes = {
        "source_missing",
        "missing_required_document_role",
        "source_extraction_failed",
        "source_page_requires_review",
    }
    for index, blocker in enumerate(blockers, 1):
        evidence = []
        if isinstance(blocker.get("document_id"), str):
            evidence.append({"document_id": blocker["document_id"], "locator": "document"})
        findings.append(
            {
                "id": f"BLOCKER-{index}",
                "key": blocker["code"],
                "kind": "check",
                "status": "missing" if blocker["code"] in missing_codes else "conflicting",
                "value": blocker["message"],
                "risk_levels": ["R4"],
                "evidence": evidence,
                "authorities": [],
                "origin": COMPUTED_ORIGIN,
            }
        )
    return findings


def _handover_markdown(handover: dict[str, Any]) -> str:
    lines = [
        "# Draft NDA proof-of-work handover",
        "",
        f"- **Matter:** {handover['matter_id']}",
        f"- **Status:** {handover['status']}",
        f"- **Jurisdiction:** {handover['jurisdiction']}",
        f"- **As of:** {handover['as_of']}",
        "- **Human approval required:** true",
        "- **External action authorised:** false",
        "- **Draft only:** true",
        "",
        "## Origin labels",
        "",
        f"- Supplied analysis: `{handover['supplied_analysis_origin']}`",
        f"- Computed checks: `{handover['computed_checks_origin']}`",
        "",
    ]
    raw_rereview = handover.get("rereview")
    rereview: dict[str, Any] = raw_rereview if isinstance(raw_rereview, dict) else {}
    if rereview.get("enabled"):
        raw_counts = rereview.get("counts")
        raw_lineage = rereview.get("lineage")
        rc: dict[str, Any] = raw_counts if isinstance(raw_counts, dict) else {}
        lineage: dict[str, Any] = raw_lineage if isinstance(raw_lineage, dict) else {}
        lines += [
            "## Re-review",
            "",
            f"- Prior issues carried forward: {rc.get('carried_forward_issues', 0)}",
            f"- Prior issues reopened: {rc.get('reopened_issues', 0)}",
            f"- Review decisions carried forward: {rc.get('carried_forward_decisions', 0)}",
            f"- Review decisions reopened: {rc.get('reopened_decisions', 0)}",
            f"- Baseline matches previous proposed version: {str(lineage.get('baseline_matches_previous_proposed')).lower()}",
            "- Carried-forward decisions remain draft-only. Reopened items need fresh human review.",
            "",
        ]
    lines += [
        "## Blockers",
        "",
    ]
    if handover["blockers"]:
        for blocker in handover["blockers"]:
            lines.append(f"- **{blocker['code']}**: {blocker['message']}")
    else:
        lines.append("- None in computed checks. This does not prove completeness or legal correctness.")
    lines += ["", "## Supplied issues", ""]
    if handover["issues"]:
        for issue in handover["issues"]:
            rereview_note = ""
            if isinstance(issue.get("rereview"), dict):
                rereview_note = f" Re-review: `{issue['rereview'].get('status')}`."
            lines.append(
                f"- **{issue['id']}** ({issue['key']}, {', '.join(issue['risk_levels'])}) at {issue['document_id']} {issue['locator']}: "
                f"{issue['summary']} Quote check: `{issue['computed_quote_check']['status']}`.{rereview_note}"
            )
    else:
        lines.append("- None supplied.")
    lines += ["", "## Proposed draft edits", ""]
    if handover["draft_edits"]:
        for change in handover["draft_edits"]:
            lines.append(
                f"- **{change['id']}** ({change['issue_id']}): {change['status']} "
                f"at {change['document_id']} {change['locator']}."
            )
    else:
        lines.append("- None supplied.")
    lines += ["", "## Unresolved decisions", ""]
    if handover["unresolved_decisions"]:
        for decision in handover["unresolved_decisions"]:
            owner = decision.get("owner") or "unassigned"
            lines.append(
                f"- **{decision['id']}** ({decision['kind']}, issue {decision['issue_id']}): "
                f"{decision.get('summary') or decision.get('note') or decision.get('status')} "
                f"(owner: {owner}; status: {decision['status']})."
            )
    else:
        lines.append("- None recorded.")
    lines += ["", "## Next actions", ""]
    if handover["next_actions"]:
        for action in handover["next_actions"]:
            owner = action.get("owner") or "unassigned"
            deadline = action.get("deadline") or "no deadline supplied"
            lines.append(f"- {action['action']} (owner: {owner}; deadline: {deadline}).")
    else:
        lines.append("- None generated.")
    lines += ["", "## Outputs", ""]
    for name, info in handover["outputs"].items():
        lines.append(f"- `{name}` — {info['label']} ({info['format']})")
    lines += ["", f"> {NOTE}", ""]
    for limitation in handover["limitations"]:
        lines.append(f"- {limitation}")
    return "\n".join(lines) + "\n"


def run_nda_workflow(
    input_path: str | Path,
    output_dir: str | Path,
    *,
    fmt: str = "md",
    desk: bool = False,
    source_root: str | Path | None = None,
    previous_run: str | Path | None = None,
    review_records: list[str | Path] | None = None,
) -> dict[str, Any]:
    """Run the complete fictional NDA proof-of-work workflow."""
    fmt_key = fmt.strip().lower() if isinstance(fmt, str) else ""
    if fmt_key not in REPORT_FORMATS:
        raise ValueError("format must be one of: md, html, json")
    source_file = Path(input_path).resolve()
    root = Path(source_root).resolve() if source_root is not None else source_file.parent
    if not root.is_dir():
        raise ValueError("source root must be an existing directory")
    payload = _validate_input(_load_json_bounded(source_file, "workflow input"))
    target_dir = Path(output_dir)
    if target_dir.exists():
        raise FileExistsError(f"output directory already exists: {target_dir}")
    analysis_files = payload["analysis_files"]
    recipient_path = _resolve_relative(root, analysis_files["recipient_brief"], "recipient_brief path")
    counter_path = _resolve_relative(root, analysis_files["discloser_counterproposal"], "discloser_counterproposal path")
    recipient_brief = _validate_recipient_brief(
        _load_json_bounded(recipient_path, "recipient brief"),
        {item["id"] for item in payload["documents"]},
    )
    counterproposal = _validate_counterproposal(
        _load_json_bounded(counter_path, "discloser counterproposal"),
        {issue["id"] for issue in recipient_brief["issues"]},
    )
    review_record_paths = [Path(item) for item in (review_records or [])]
    if review_record_paths and previous_run is None:
        raise ValueError("review records require a previous run")
    previous = _load_previous_run(previous_run) if previous_run is not None else None
    rereview_enabled = previous is not None

    inventory, documents, blockers = _extract_documents(payload, root)
    available_roles = {doc["role"] for doc in inventory if doc["state"] == "available"}
    for role in REQUIRED_ROLES:
        if role not in available_roles:
            blockers.append(
                {
                    "code": "missing_required_document_role",
                    "role": role,
                    "message": f"Required document role is missing or unreadable: {role}.",
                }
            )
    baseline_id = payload["baseline_document_id"]
    proposed_id = payload["proposed_document_id"]
    if baseline_id not in documents or documents[baseline_id]["state"] != "available":
        blockers.append(
            {
                "code": "baseline_version_unavailable",
                "document_id": baseline_id,
                "message": f"Baseline agreement {baseline_id} is unavailable for checks.",
            }
        )
    if proposed_id not in documents or documents[proposed_id]["state"] != "available":
        blockers.append(
            {
                "code": "proposed_version_unavailable",
                "document_id": proposed_id,
                "message": f"Proposed agreement {proposed_id} is unavailable for comparison and edit checks.",
            }
        )

    previous_usable = False
    lineage_match: bool | None = None
    rereview_issues: list[dict[str, Any]] = []
    rereview_decisions: list[dict[str, Any]] = []
    prior_issue_entries: list[dict[str, Any]] = []
    decisions_by_issue: dict[str, dict[str, Any]] = {}
    baseline_text = documents.get(baseline_id, {}).get("text") if isinstance(documents.get(baseline_id), dict) else None
    proposed_text = documents.get(proposed_id, {}).get("text") if isinstance(documents.get(proposed_id), dict) else None
    baseline_actual_sha = (
        next((item.get("actual_sha256") for item in inventory if item.get("document_id") == baseline_id), None)
    )
    if previous is not None:
        if previous["matter_id"] != payload["matter_id"]:
            blockers.append(
                {
                    "code": "previous_run_matter_mismatch",
                    "message": "The previous run handover belongs to a different matter and was not merged.",
                }
            )
        else:
            previous_usable = True
            previous_ids = {str(item["id"]) for item in previous["issues"]}
            current_ids = {str(item["id"]) for item in recipient_brief["issues"]}
            clash = sorted(previous_ids & current_ids)
            if clash:
                raise ValueError(
                    "current analysis reuses previous issue id(s): " + ", ".join(clash)
                    + ". Use new issue ids for revised or new issues."
                )
            lineage_match = baseline_actual_sha == previous["proposed_sha256"]
            if not lineage_match:
                blockers.append(
                    {
                        "code": "rereview_lineage_mismatch",
                        "message": (
                            "The current baseline document hash does not match the previous run proposed document hash. "
                            "Re-review lineage is not established."
                        ),
                    }
                )
            _records, decisions_by_issue = _load_review_records(
                review_record_paths,
                payload["matter_id"],
                previous_ids,
                blockers,
            )
            previous_changes = [item for item in previous["draft_edits"] if isinstance(item, dict)]
            for previous_issue in previous["issues"]:
                audit, decision_entry = _evaluate_previous_issue(
                    previous_issue,
                    previous_changes,
                    baseline_text if isinstance(baseline_text, str) else None,
                    proposed_text if isinstance(proposed_text, str) else None,
                    decisions_by_issue,
                )
                rereview_issues.append(audit)
                if decision_entry is not None:
                    rereview_decisions.append(
                        {
                            "issue_id": previous_issue["id"],
                            "locator": audit["locator"],
                            "issue_reasons": list(audit["reasons"]),
                            **decision_entry,
                        }
                    )
                previous_quote_check = previous_issue.get("computed_quote_check")
                if not isinstance(previous_quote_check, dict):
                    previous_quote_check = {
                        "status": "not_computed",
                        "reason": "Previous run did not include a quote check result.",
                        "origin": COMPUTED_ORIGIN,
                    }
                prior_issue_entries.append(
                    {
                        "id": previous_issue.get("id"),
                        "origin": SUPPLIED_ORIGIN,
                        "source_file": "previous run",
                        "carried_from_previous_run": True,
                        "key": previous_issue.get("key"),
                        "document_id": previous_issue.get("document_id"),
                        "locator": previous_issue.get("locator"),
                        "quote": previous_issue.get("quote"),
                        "risk_levels": previous_issue.get("risk_levels", []),
                        "status": previous_issue.get("status"),
                        "summary": previous_issue.get("summary"),
                        "rationale": previous_issue.get("rationale"),
                        "exposed_party": previous_issue.get("exposed_party"),
                        "owner": previous_issue.get("owner"),
                        "change_id": previous_issue.get("change_id"),
                        "supplied_analysis_unverified": True,
                        "computed_quote_check": {
                            **previous_quote_check,
                            "origin": COMPUTED_ORIGIN,
                            "reused_from_previous_run": True,
                        },
                        "rereview": audit,
                        "human_review_required": True,
                    }
                )

    issues = recipient_brief["issues"]
    changes = recipient_brief["changes"]
    findings_for_quotes: list[dict[str, Any]] = []
    for issue in issues:
        findings_for_quotes.append(
            {
                "id": issue["id"],
                "key": issue["key"],
                "evidence": [
                    {
                        "document_id": issue["document_id"],
                        "locator": issue["locator"],
                        "quote": issue["quote"],
                    }
                ],
            }
        )
    quote_payload = {
        "documents": [
            {
                "document_id": doc["document_id"],
                "state": doc["state"],
                "text": doc["text"],
                "pages": doc["pages"],
            }
            for doc in documents.values()
        ],
        "findings": findings_for_quotes,
    }
    quote_result = verify_quotes(quote_payload)
    quote_by_issue: dict[str, dict[str, Any]] = {}
    for citation in quote_result["citations"]:
        finding_index = citation.get("finding_index")
        if isinstance(finding_index, int) and 0 <= finding_index < len(issues):
            issue_id = issues[finding_index]["id"]
            quote_by_issue[issue_id] = {**citation, "origin": COMPUTED_ORIGIN}
    for issue in issues:
        checked = quote_by_issue.get(issue["id"])
        if checked is None:
            blockers.append(
                {
                    "code": "quote_verification_failed",
                    "issue_id": issue["id"],
                    "document_id": issue["document_id"],
                    "message": f"Issue {issue['id']} has no computed quotation result.",
                }
            )
        elif checked["status"] not in ("matched_exact", "matched_normalized"):
            blockers.append(
                {
                    "code": "quote_verification_failed",
                    "issue_id": issue["id"],
                    "document_id": issue["document_id"],
                    "message": f"Issue {issue['id']} quotation check returned {checked['status']}: {checked.get('reason', '')}",
                }
            )

    reference_documents = [
        {"document_id": doc["document_id"], "state": doc["state"], "text": doc["text"]}
        for doc in documents.values()
    ]
    reference_result = resolve_references({"documents": reference_documents})
    if reference_result["status"] != "ok":
        blockers.append(
            {
                "code": "reference_check_failed",
                "message": (
                    "Reference check requires review: "
                    f"broken={reference_result['counts']['broken']}, "
                    f"ambiguous={reference_result['counts']['ambiguous']}, "
                    f"circular={reference_result['counts']['circular']}, "
                    f"self={reference_result['counts']['self_references']}, "
                    f"unreadable={reference_result['counts']['unreadable_documents']}."
                ),
            }
        )
    completeness_result = check_completeness({"documents": reference_documents})
    if completeness_result["status"] != "ok":
        blockers.append(
            {
                "code": "completeness_check_failed",
                "message": (
                    "Structural completeness check requires review: "
                    f"missing={completeness_result['counts']['missing']}, "
                    f"gaps={completeness_result['counts']['gaps']}."
                ),
            }
        )
    chronology_result = build_chronology(
        {
            "documents": [
                {
                    "document_id": doc["document_id"],
                    "title": doc["title"],
                    "version": doc["version"],
                    "date": doc["date"],
                    "text": doc["text"] or "",
                }
                for doc in documents.values()
            ]
        }
    )
    if chronology_result["status"] != "ok":
        blockers.append(
            {
                "code": "chronology_check_failed",
                "message": f"Chronology check requires review: {chronology_result['counts']['unresolved']} unresolved, {chronology_result['counts']['conflicts']} conflicts.",
            }
        )
    cross_border_result = route_cross_border(
        {
            "jurisdiction": payload["jurisdiction"],
            "documents": [
                {"document_id": doc["document_id"], "text": doc["text"] or ""}
                for doc in documents.values()
            ],
        }
    )
    if cross_border_result["status"] != "no_cross_border_flag":
        blockers.append(
            {
                "code": "cross_border_specialist_review",
                "message": f"Cross-border routing flagged {cross_border_result['counts']['total_flags']} item(s) for specialist review.",
            }
        )
    precedence_result = resolve_issues({"findings": findings_for_quotes})

    draft_edits, edit_blockers, unintended_match = _verify_draft_edits(
        changes,
        documents.get(baseline_id),
        documents.get(proposed_id),
        baseline_id,
    )
    blockers.extend(edit_blockers)

    comparison: dict[str, Any]
    baseline_path = root / next(item["path"] for item in payload["documents"] if item["id"] == baseline_id)
    proposed_path = root / next(item["path"] for item in payload["documents"] if item["id"] == proposed_id)
    if documents.get(baseline_id, {}).get("state") == "available" and documents.get(proposed_id, {}).get("state") == "available":
        comparison = {**compare_documents(baseline_path, proposed_path), "origin": COMPUTED_ORIGIN}
    else:
        comparison = {
            "origin": COMPUTED_ORIGIN,
            "status": "unavailable",
            "note": "Comparison was not computed because the baseline or proposed file is unavailable.",
            "human_review_required": True,
        }

    unresolved_decisions: list[dict[str, Any]] = []
    for decision in recipient_brief["decisions"]:
        status = decision["status"]
        unresolved = status.strip().lower() not in ("closed", "resolved", "agreed")
        unresolved_decisions.append(
            {
                "id": decision["id"],
                "kind": "recipient_decision",
                "origin": SUPPLIED_ORIGIN,
                "source_file": recipient_path.name,
                "issue_id": decision["issue_id"],
                "change_id": decision["change_id"],
                "owner": decision.get("owner"),
                "status": status,
                "note": decision.get("note", ""),
                "unresolved": unresolved,
            }
        )
    for response in counterproposal["responses"]:
        status = response["status"]
        unresolved = status.strip().lower() not in ("closed", "resolved", "agreed")
        unresolved_decisions.append(
            {
                "id": response["id"],
                "kind": "discloser_counterproposal",
                "origin": SUPPLIED_ORIGIN,
                "source_file": counter_path.name,
                "issue_id": response["issue_id"],
                "owner": response.get("owner"),
                "status": status,
                "position": response["position"],
                "summary": response["summary"],
                "proposed_wording": response.get("proposed_wording", ""),
                "rationale": response["rationale"],
                "unresolved": unresolved,
            }
        )
    for issue_audit in rereview_issues:
        decision_entry = issue_audit.get("decision")
        if not isinstance(decision_entry, dict):
            continue
        if decision_entry.get("status") not in ("reopened_requires_review", "conflict_requires_review"):
            continue
        unresolved_decisions.append(
            {
                "id": f"RR-{decision_entry['finding_id']}",
                "kind": "reopened_review_decision",
                "origin": SUPPLIED_ORIGIN,
                "source_file": decision_entry.get("source_file"),
                "issue_id": decision_entry["finding_id"],
                "owner": decision_entry.get("reviewer"),
                "status": decision_entry["status"],
                "decision": decision_entry.get("decision"),
                "note": decision_entry.get("note", ""),
                "reviewer": decision_entry.get("reviewer"),
                "reasons": list(issue_audit["reasons"]),
                "unresolved": True,
            }
        )
    unresolved_count = sum(1 for item in unresolved_decisions if item["unresolved"])
    next_actions: list[dict[str, Any]] = []
    seen_actions: set[tuple[Any, ...]] = set()
    for blocker in blockers:
        action_text = f"Resolve computed blocker {blocker['code']}: {blocker['message']}"
        blocker_key = (blocker["code"], blocker.get("document_id"), blocker.get("issue_id"), blocker.get("change_id"))
        if blocker_key not in seen_actions:
            seen_actions.add(blocker_key)
            next_actions.append(
                {
                    "key": blocker["code"],
                    "action": action_text,
                    "owner": None,
                    "deadline": None,
                }
            )
    for item in unresolved_decisions:
        if not item["unresolved"]:
            continue
        if item["kind"] == "recipient_decision":
            text = f"Review supplied decision {item['id']} for issue {item['issue_id']} before relying on draft wording."
            decision_key = ("decision", item["id"])
        elif item["kind"] == "reopened_review_decision":
            text = (
                f"Re-review earlier draft decision {item.get('decision') or 'conflict'} on issue {item['issue_id']} "
                "because its clause or evidence changed."
            )
            decision_key = ("reopened-review-decision", item["id"])
        else:
            text = f"Review discloser counterproposal {item['id']} on issue {item['issue_id']}."
            decision_key = ("counterproposal", item["id"])
        if decision_key not in seen_actions:
            seen_actions.add(decision_key)
            next_actions.append(
                {
                    "key": item["issue_id"],
                    "action": text,
                    "owner": item.get("owner"),
                    "deadline": None,
                }
            )

    issue_register_entries: list[dict[str, Any]] = []
    for issue in issues:
        quote_check = quote_by_issue.get(
            issue["id"],
            {
                "status": "not_computed",
                "reason": "No quotation result was computed.",
                "origin": COMPUTED_ORIGIN,
            },
        )
        issue_register_entries.append(
            {
                "id": issue["id"],
                "origin": SUPPLIED_ORIGIN,
                "source_file": recipient_path.name,
                "key": issue["key"],
                "document_id": issue["document_id"],
                "locator": issue["locator"],
                "quote": issue["quote"],
                "risk_levels": [issue["risk"]],
                "status": issue["status"],
                "summary": issue["summary"],
                "rationale": issue["rationale"],
                "exposed_party": issue.get("exposed_party"),
                "owner": issue.get("owner"),
                "change_id": issue.get("change_id"),
                "supplied_analysis_unverified": True,
                "computed_quote_check": quote_check,
                "human_review_required": True,
                **({"rereview": {"status": "new_in_this_run", "reopened": False, "reasons": ["new_in_this_run"], "decision": None}} if rereview_enabled else {}),
            }
        )
    all_issue_register_entries = prior_issue_entries + issue_register_entries
    blocker_findings = _blocker_findings(blockers)
    readiness = BLOCKED if blockers else DRAFT
    report_findings = [
        {
            "id": item["id"],
            "key": item["key"],
            "kind": "issue",
            "status": item["status"],
            "value": item["summary"],
            "risk_levels": item["risk_levels"],
            "evidence": [
                {
                    "document_id": item["document_id"],
                    "locator": item["locator"],
                    "quote": item["quote"],
                }
            ],
            "authorities": [],
            "origin": item["origin"],
            "source_file": item["source_file"],
        }
        for item in all_issue_register_entries
    ] + blocker_findings
    report_changes = [
        {
            "id": item["id"],
            "issue_id": item["issue_id"],
            "document_id": item["document_id"],
            "clause": item["locator"],
            "locator": item["locator"],
            "original": item["original"],
            "proposed": item["proposed"],
            "reason": item["reason"],
            "status": item["status"],
            "origin": item["origin"],
        }
        for item in draft_edits
    ]
    report_payload: dict[str, Any] = {
        "matter_id": payload["matter_id"],
        "scope": payload["task"],
        "status": readiness,
        "findings": report_findings,
        "changes": report_changes,
        "actions": next_actions,
        "summary": {
            "status": readiness,
            "matter_id": payload["matter_id"],
            "review_required": True,
            "unresolved_decisions": unresolved_count,
            "computed_blockers": len(blockers),
            **DRAFT_FLAGS,
        },
        **DRAFT_FLAGS,
    }

    carried_forward_issues = sum(1 for item in rereview_issues if not item["reopened"])
    reopened_issues = sum(1 for item in rereview_issues if item["reopened"])
    carried_forward_decisions = sum(1 for item in rereview_decisions if item.get("status") == "carried_forward")
    reopened_decisions = sum(
        1 for item in rereview_decisions if item.get("status") in ("reopened_requires_review", "conflict_requires_review")
    )
    counts = {
        "documents": len(inventory),
        "available_documents": sum(1 for item in inventory if item["state"] == "available"),
        "supplied_issues": len(issues),
        "prior_issues": len(rereview_issues),
        "carried_forward_issues": carried_forward_issues,
        "reopened_issues": reopened_issues,
        "carried_forward_decisions": carried_forward_decisions,
        "reopened_decisions": reopened_decisions,
        "draft_edits": len(draft_edits),
        "verified_draft_edits": sum(
            1 for item in draft_edits if item["verification"]["verified_against_both_versions"]
        ),
        "unresolved_decisions": unresolved_count,
        "computed_blockers": len(blockers),
        "quote_matched": sum(
            1 for citation in quote_result["citations"] if citation["status"] in ("matched_exact", "matched_normalized")
        ),
        "quote_total": quote_result["counts"]["total"],
        "references_resolved": reference_result["counts"]["resolved"],
        "completeness_found": completeness_result["counts"]["found"],
        "completeness_missing": completeness_result["counts"]["missing"],
        "comparison_changes": comparison.get("change_count"),
        "cross_border_flags": cross_border_result["counts"]["total_flags"],
    }

    report_name = f"review-memo.{fmt_key}"
    report_label = REPORT_FORMATS[fmt_key]
    rereview_counts = {
        "prior_issues": len(rereview_issues),
        "carried_forward_issues": carried_forward_issues,
        "reopened_issues": reopened_issues,
        "review_decisions": len(rereview_decisions),
        "carried_forward_decisions": carried_forward_decisions,
        "reopened_decisions": reopened_decisions,
    }
    rereview_data: dict[str, Any] | None = None
    if rereview_enabled and previous is not None:
        rereview_data = {
            "schema_version": 1,
            "record_type": "contract-intelligence-nda-workflow-rereview",
            "matter_id": payload["matter_id"],
            "origin": COMPUTED_ORIGIN,
            "previous_run": {
                "handover_sha256": previous["handover_sha256"],
                "matter_id": previous["matter_id"],
                "status": previous["status"],
                "baseline_document_id": previous["baseline_document_id"],
                "proposed_document_id": previous["proposed_document_id"],
                "proposed_sha256": previous["proposed_sha256"],
            },
            "lineage": {
                "current_baseline_document_id": baseline_id,
                "current_baseline_sha256": baseline_actual_sha,
                "previous_proposed_sha256": previous["proposed_sha256"],
                "baseline_matches_previous_proposed": lineage_match,
                "matter_matches_previous_run": previous_usable,
            },
            "issues": rereview_issues,
            "decisions": rereview_decisions,
            "counts": rereview_counts,
            "limitations": list(REREVIEW_LIMITATIONS),
            "note": (
                "Carried-forward decisions remain draft-only. Reopened items need fresh human review. "
                "No decision was approved, waived or taken by this workflow."
            ),
            **DRAFT_FLAGS,
        }
    outputs: dict[str, dict[str, str]] = {
        "inventory.json": {"label": "Computed document inventory and source hashes", "format": "JSON"},
        "computed-checks.json": {"label": "Computed checks and blockers", "format": "JSON"},
        "issue-register.json": {"label": "Cited issue register (supplied analysis plus quote checks)", "format": "JSON"},
        "draft-edits.json": {"label": "Proposed draft edits with two-version verification", "format": "JSON"},
        "comparison.json": {"label": "Mechanical comparison of both agreement versions", "format": "JSON"},
        "unresolved-decisions.json": {"label": "Unresolved supplied decisions and counterproposals", "format": "JSON"},
        "review-payload.json": {"label": "Local review payload", "format": "JSON"},
        "review.html": {"label": "Static local review preview; use review-ui to record decisions", "format": "HTML"},
        report_name: {"label": "Draft review memo export", "format": report_label},
        "handover.json": {"label": "Structured handover record", "format": "JSON"},
        "handover.md": {"label": "Readable handover summary", "format": "Markdown"},
    }
    if rereview_data is not None:
        outputs["rereview.json"] = {
            "label": "Re-review lineage, carried-forward issues and decisions, and reopened items",
            "format": "JSON",
        }

    if desk:
        outputs["desk.html"] = {"label": "Offline review desk", "format": "HTML"}
    target_dir.parent.mkdir(parents=True, exist_ok=True)
    target_dir.mkdir(mode=0o700)
    os.chmod(target_dir, 0o700)
    try:
        def write_private(name: str, text: str) -> None:
            target = target_dir / name
            with target.open("x", encoding="utf-8", newline="\n") as stream:
                stream.write(text)
            os.chmod(target, 0o600)

        def write_json(name: str, data: Any) -> None:
            write_private(name, json.dumps(data, indent=2, ensure_ascii=False) + "\n")

        write_json(
            "inventory.json",
            {
                "matter_id": payload["matter_id"],
                "origin": COMPUTED_ORIGIN,
                "documents": inventory,
                "limitation": "Inventory and hashes of supplied files only. Contents and authority are not authenticated.",
                **DRAFT_FLAGS,
            },
        )
        computed_checks = {
            "matter_id": payload["matter_id"],
            "origin": COMPUTED_ORIGIN,
            "status": "blocked" if blockers else "ok",
            "blockers": blockers,
            "quote_verification": quote_result,
            "reference_resolution": reference_result,
            "completeness": completeness_result,
            "chronology": chronology_result,
            "cross_border": cross_border_result,
            "issue_precedence": precedence_result,
            "limitations": list(LIMITATIONS),
            **DRAFT_FLAGS,
        }
        write_json("computed-checks.json", computed_checks)
        write_json(
            "issue-register.json",
            {
                "matter_id": payload["matter_id"],
                "origin_legend": {
                    SUPPLIED_ORIGIN: "Supplied by the caller and not verified by software.",
                    COMPUTED_ORIGIN: "Computed by deterministic software checks from supplied files.",
                },
                "issues": all_issue_register_entries,
                "blocker_findings": blocker_findings,
                "counts": {
                    "issues": len(all_issue_register_entries),
                    "blocker_findings": len(blocker_findings),
                },
                "note": "Supplied findings are negotiation input, not legal advice. Quote checks confirm text presence only.",
                **DRAFT_FLAGS,
                "human_review_required": True,
            },
        )
        write_json(
            "draft-edits.json",
            {
                "matter_id": payload["matter_id"],
                "baseline_document_id": baseline_id,
                "proposed_document_id": proposed_id,
                "origin_legend": {
                    SUPPLIED_ORIGIN: "Proposed wording supplied by the caller.",
                    COMPUTED_ORIGIN: "Verification computed from both supplied versions.",
                },
                "proposed_version_matches_intended_edits": unintended_match,
                "changes": draft_edits,
                "counts": {
                    "changes": len(draft_edits),
                    "verified": counts["verified_draft_edits"],
                },
                "limitation": "Exact text verification only. It does not check formatting, clause context, approval or legal effect.",
                **DRAFT_FLAGS,
            },
        )
        write_json("comparison.json", {**comparison, **DRAFT_FLAGS})
        write_json(
            "unresolved-decisions.json",
            {
                "matter_id": payload["matter_id"],
                "origin": SUPPLIED_ORIGIN,
                "decisions": unresolved_decisions,
                "counts": {
                    "total": len(unresolved_decisions),
                    "unresolved": unresolved_count,
                },
                "note": "No decision was approved, waived or taken by this workflow. Owners are copied only when supplied.",
                **DRAFT_FLAGS,
            },
        )
        if rereview_data is not None:
            write_json("rereview.json", rereview_data)
        review_payload = {
            "matter_id": payload["matter_id"],
            "status": readiness,
            "findings": report_findings,
            "summary": report_payload["summary"],
            **DRAFT_FLAGS,
        }
        write_json("review-payload.json", review_payload)
        write_private("review.html", build_review_html(review_payload))

        report_path = export_report(report_payload, target_dir / report_name, fmt_key)
        os.chmod(report_path, 0o600)

        recheck_hashes: dict[str, str | None] = {}
        for item in payload["documents"]:
            path = _resolve_relative(root, item["path"], f"document {item['id']} path")
            recheck_hashes[item["id"]] = _sha256_file(path)
        source_hash_check_docs = []
        unchanged = True
        for item in inventory:
            before = item["actual_sha256"]
            after = recheck_hashes[item["document_id"]]
            same = before == after
            unchanged = unchanged and same
            source_hash_check_docs.append(
                {
                    "document_id": item["document_id"],
                    "path": item["path"],
                    "before_sha256": before,
                    "after_sha256": after,
                    "expected_sha256": item["expected_sha256"],
                    "hash_matches_expected": item["hash_matches_expected"],
                    "unchanged_by_workflow": same,
                }
            )
        if any(
            not check["unchanged_by_workflow"] and documents[check["document_id"]]["state"] != "unreadable"
            for check in source_hash_check_docs
        ):
            # Never leave already-rendered reports with a stale, less restrictive status.
            raise ValueError("source_changed_during_run: discard all outputs and retry with stable sources")
        rereview_handover: dict[str, Any] = {"enabled": rereview_enabled}
        if rereview_data is not None:
            rereview_handover.update(
                {
                    "output_file": "rereview.json",
                    "previous_run": rereview_data["previous_run"],
                    "lineage": rereview_data["lineage"],
                    "counts": rereview_counts,
                    "note": (
                        "Carried-forward review decisions remain draft-only. "
                        "Reopened items need fresh human review."
                    ),
                }
            )
        handover: dict[str, Any] = {
            "schema_version": 1,
            "record_type": "contract-intelligence-nda-workflow-handover",
            "matter_id": payload["matter_id"],
            "jurisdiction": payload["jurisdiction"],
            "as_of": payload["as_of"],
            "synthetic": payload["synthetic"],
            "task": payload["task"],
            "status": readiness,
            "review_required": True,
            "supplied_analysis_origin": SUPPLIED_ORIGIN,
            "computed_checks_origin": COMPUTED_ORIGIN,
            "counts": counts,
            "blockers": blockers,
            "source_hash_check": {
                "unchanged_after_run": unchanged,
                "documents": source_hash_check_docs,
            },
            "issues": all_issue_register_entries,
            "draft_edits": draft_edits,
            "unresolved_decisions": unresolved_decisions,
            "next_actions": next_actions,
            "rereview": rereview_handover,
            "outputs": outputs,
            "report": {
                "file": report_name,
                "format": fmt_key,
                "format_label": report_label,
            },
            "review": {
                "payload_file": "review-payload.json",
                "preview_file": "review.html",
                "server_started": False,
                "record_command": "contract-intel review-ui OUTPUT/review-payload.json --record OUTPUT/review-record.json",
            },
            "limitations": list(LIMITATIONS),
            "note": NOTE,
            **DRAFT_FLAGS,
            "no_external_action_taken": True,
        }
        if desk:
            from .nda_desk import render_desk
            write_private("desk.html", render_desk(handover, documents))
        write_json("handover.json", handover)
        write_private("handover.md", _handover_markdown(handover))
    except Exception:
        shutil.rmtree(target_dir, ignore_errors=True)
        raise
    result: dict[str, Any] = {
        "status": readiness,
        "matter_id": payload["matter_id"],
        "output_directory": str(target_dir),
        "report_file": report_name,
        "report_format": fmt_key,
        "report_format_label": report_label,
        "counts": counts,
        "computed_blocker_count": len(blockers),
        "unresolved_decisions": unresolved_count,
        "review_required": True,
        "no_external_action_taken": True,
        **DRAFT_FLAGS,
    }
    if rereview_data is not None:
        result["rereview"] = {
            "enabled": True,
            "counts": rereview_counts,
            "output_file": "rereview.json",
        }
    return result
