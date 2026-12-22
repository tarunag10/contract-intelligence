"""Build a document timeline and flag explicit amendments and unclear priority.

Only explicit ``supersedes`` fields and explicit wording such as ``amends
clause 5.2`` create override links. An unclear priority order stays unresolved.
This is a structural chronology, not a legal opinion on which term prevails.
"""
from __future__ import annotations

import re
from datetime import date
from typing import Any

DRAFT_FLAGS = {
    "human_approval_required": True,
    "external_action_authorised": False,
    "draft_only": True,
    "note": "Software check only. Not legal advice and not approval to sign, send, terminate, waive or pay.",
}
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_AMEND_RE = re.compile(
    r"\b(amends?|amending|deletes?|deleting|replaces?|replacing|supersedes?)\s+"
    r"(clause|section|paragraph|schedule|annex|appendix)?\s*"
    r"([0-9]+(?:\.[0-9]+)*|[A-Za-z]+\s+[0-9]+[A-Za-z]?)",
    re.IGNORECASE,
)


def _documents(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [d for d in payload if isinstance(d, dict)]
    if isinstance(payload, dict) and isinstance(payload.get("documents"), list):
        return [d for d in payload["documents"] if isinstance(d, dict)]
    return []


def _doc_date(doc: dict[str, Any]) -> tuple[str | None, str | None]:
    raw = doc.get("effective_date", doc.get("date"))
    if raw is None:
        return None, "no date supplied"
    if not isinstance(raw, str) or not _DATE_RE.match(raw.strip()):
        return None, f"invalid date format: {raw!r}"
    value = raw.strip()
    try:
        date.fromisoformat(value)
    except ValueError:
        return None, f"invalid calendar date: {value}"
    return value, None


def _doc_type(doc: dict[str, Any]) -> str:
    raw = doc.get("type") or doc.get("document_type") or doc.get("title") or ""
    lowered = str(raw).lower()
    if "side letter" in lowered:
        return "side_letter"
    if "order form" in lowered or "purchase order" in lowered:
        return "order_form"
    if "amend" in lowered:
        return "amendment"
    if "schedule" in lowered:
        return "schedule"
    if "deed" in lowered:
        return "deed"
    if "nda" in lowered or "non-disclosure" in lowered or "confidentiality agreement" in lowered:
        return "nda"
    if "master" in lowered or "msa" in lowered:
        return "master_agreement"
    if "contract" in lowered or "agreement" in lowered:
        return "agreement"
    return "document"


def _supersedes_list(doc: dict[str, Any]) -> list[str]:
    raw = doc.get("supersedes")
    if isinstance(raw, str) and raw.strip():
        return [raw.strip()]
    if isinstance(raw, list):
        return [str(item).strip() for item in raw if str(item).strip()]
    return []


def build_chronology(payload: Any) -> dict[str, Any]:
    """Build a sorted timeline, explicit override list and unresolved conflicts."""
    documents = _documents(payload)
    parsed: list[dict[str, Any]] = []
    unresolved: list[dict[str, Any]] = []
    for index, doc in enumerate(documents):
        doc_id = str(doc.get("document_id", f"doc-{index + 1}"))
        doc_date, date_error = _doc_date(doc)
        if date_error:
            unresolved.append(
                {
                    "kind": "undated_document",
                    "document_id": doc_id,
                    "reason": date_error,
                    "status": "unresolved",
                }
            )
        parsed.append(
            {
                "document_id": doc_id,
                "title": str(doc.get("title") or doc.get("name") or doc_id),
                "document_type": _doc_type(doc),
                "date": doc_date,
                "version": doc.get("version"),
                "supersedes": _supersedes_list(doc),
                "text": doc.get("text") if isinstance(doc.get("text"), str) else "",
                "original_index": index,
            }
        )

    dated = sorted(
        [d for d in parsed if d["date"] is not None],
        key=lambda d: (d["date"], d["original_index"]),
    )
    undated = [d for d in parsed if d["date"] is None]
    ordered = dated + undated
    timeline: list[dict[str, Any]] = []
    for order, doc in enumerate(ordered, start=1):
        timeline.append(
            {
                "order": order,
                "document_id": doc["document_id"],
                "title": doc["title"],
                "document_type": doc["document_type"],
                "date": doc["date"],
                "version": doc["version"],
                "order_status": "dated" if doc["date"] is not None else "undated",
                "supersedes": doc["supersedes"],
            }
        )

    docs_by_id = {d["document_id"]: d for d in parsed}
    overrides: list[dict[str, Any]] = []
    conflicts: list[dict[str, Any]] = []
    amended_targets: dict[str, list[str]] = {}
    superseded_ids: set[str] = set()

    for doc in parsed:
        for target_id in doc["supersedes"]:
            if target_id not in docs_by_id:
                unresolved.append(
                    {
                        "kind": "unknown_supersedes_target",
                        "document_id": doc["document_id"],
                        "target": target_id,
                        "reason": "Explicit supersedes target is not in the supplied bundle.",
                        "status": "unresolved",
                    }
                )
                continue
            target = docs_by_id[target_id]
            superseded_ids.add(target_id)
            overrides.append(
                {
                    "document_id": doc["document_id"],
                    "target_document_id": target_id,
                    "basis": "explicit_supersedes",
                    "target": target_id,
                    "status": "explicit",
                }
            )
            if doc["date"] and target["date"] and doc["date"] < target["date"]:
                conflicts.append(
                    {
                        "kind": "superseding_document_dated_earlier",
                        "document_id": doc["document_id"],
                        "target": target_id,
                        "reason": "The document that supersedes another is dated earlier than its target.",
                        "status": "conflict",
                    }
                )

    for doc in parsed:
        if not doc["text"]:
            continue
        for match in _AMEND_RE.finditer(doc["text"]):
            verb = match.group(1).lower()
            kind = (match.group(2) or "clause").lower()
            label = match.group(3).strip()
            target_label = f"{kind} {label.lower()}" if kind in ("schedule", "annex", "appendix") else f"clause {label.lower()}"
            overrides.append(
                {
                    "document_id": doc["document_id"],
                    "target_clause": target_label,
                    "basis": "explicit_text_amendment",
                    "verb": verb,
                    "status": "explicit",
                    "context": doc["text"][max(0, match.start() - 50): match.end() + 80].replace("\n", " ").strip()[:500],
                }
            )
            amended_targets.setdefault(target_label, []).append(doc["document_id"])


    for target_label, doc_ids in sorted(amended_targets.items()):
        unique = sorted(set(doc_ids))
        active = [doc_id for doc_id in unique if doc_id not in superseded_ids]
        if len(active) > 1:
            unresolved.append(
                {
                    "kind": "unclear_priority",
                    "target_clause": target_label,
                    "documents": active,
                    "reason": "More than one active document amends the same clause and no explicit supersedes link settles priority.",
                    "status": "unresolved",
                }
            )

    for doc in parsed:
        if doc["document_type"] in ("amendment", "side_letter", "order_form") and doc["date"] is None:
            conflicts.append(
                {
                    "kind": "undated_amendatory_document",
                    "document_id": doc["document_id"],
                    "reason": "An amendment or order form has no valid date, so its order cannot be checked.",
                    "status": "unresolved",
                }
            )

    counts = {
        "documents": len(documents),
        "dated": len(dated),
        "undated": len(undated),
        "overrides": len(overrides),
        "conflicts": len(conflicts),
        "unresolved": len(unresolved),
    }
    problems = counts["conflicts"] + counts["unresolved"]
    return {
        "status": "ok" if problems == 0 else "review_required",
        "timeline": timeline,
        "overrides": overrides,
        "conflicts": conflicts,
        "unresolved": unresolved,
        "counts": counts,
        "note": "Chronology uses supplied dates and explicit wording only. Unclear priority stays unresolved for human review.",
        **DRAFT_FLAGS,
    }
