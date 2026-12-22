"""Deterministic quotation checks against supplied document text.

This module checks only supplied text and metadata. It does not open or
authenticate source files and is not legal advice. Whitespace is normalised
only for the secondary match; digits and negation are never normalised.
"""
from __future__ import annotations

import re
from typing import Any

MAX_QUOTE_LENGTH = 500
DRAFT_FLAGS = {
    "human_approval_required": True,
    "external_action_authorised": False,
    "draft_only": True,
    "note": "Software check only. Not legal advice and not approval to sign, send, terminate, waive or pay.",
}
STATUS_KEYS = (
    "matched_exact",
    "matched_normalized",
    "missing",
    "ambiguous",
    "paraphrased_or_unsupported",
    "overlong",
    "missing_document",
)
_PAGE_RE = re.compile(r"\b(?:page|pg\.?|p\.)\s*:?\s*(\d+)\b", re.IGNORECASE)
_HAS_LOCATION_RE = re.compile(
    r"\b(?:page|pg\.?|p\.|clause|section|paragraph|schedule|annex|appendix)\s*[:\s]?\s*[0-9A-Za-z]",
    re.IGNORECASE,
)


def _flags() -> dict[str, Any]:
    return dict(DRAFT_FLAGS)


def _documents(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [d for d in payload if isinstance(d, dict)]
    if isinstance(payload, dict) and isinstance(payload.get("documents"), list):
        return [d for d in payload["documents"] if isinstance(d, dict)]
    return []


def _findings(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [f for f in payload if isinstance(f, dict)]
    if not isinstance(payload, dict):
        return []
    out: list[dict[str, Any]] = []
    for key in ("findings", "issues"):
        if isinstance(payload.get(key), list):
            out.extend(f for f in payload[key] if isinstance(f, dict))
    for handoff in payload.get("handoffs", []) if isinstance(payload.get("handoffs"), list) else []:
        if isinstance(handoff, dict) and isinstance(handoff.get("findings"), list):
            out.extend(f for f in handoff["findings"] if isinstance(f, dict))
    return out


def _normalise_ws(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def _count_occurrences(haystack: str, needle: str) -> int:
    if not needle:
        return 0
    count = 0
    start = 0
    while True:
        found = haystack.find(needle, start)
        if found == -1:
            return count
        count += 1
        start = found + 1


def _page_scope(doc: dict[str, Any], locator: str) -> tuple[str | None, str | None]:
    """Return (text, error_reason) for a page locator when pages are supplied."""
    if (locator or "").strip().lower().startswith("quote:"):
        return None, None
    match = _PAGE_RE.search(locator or "")
    if not match:
        return None, None
    page_no = int(match.group(1))
    pages = doc.get("pages")
    if not isinstance(pages, list) or not pages:
        return None, f"page locator {page_no} requires page metadata; document has no pages list"
    for page in pages:
        if not isinstance(page, dict):
            continue
        number = page.get("page") or page.get("page_number")
        if number == page_no:
            text = page.get("text")
            if isinstance(text, str):
                return text, None
            return None, f"page {page_no} has no readable text"
    return None, f"page {page_no} was not found in the supplied pages"


def _extract_citations(payload: Any) -> list[dict[str, Any]]:
    citations: list[dict[str, Any]] = []
    if isinstance(payload, dict) and isinstance(payload.get("citations"), list):
        for item in payload["citations"]:
            if isinstance(item, dict):
                citations.append(item)
    for f_index, finding in enumerate(_findings(payload)):
        evidence_items = finding.get("evidence")
        if not isinstance(evidence_items, list):
            continue
        for e_index, evidence in enumerate(evidence_items):
            if not isinstance(evidence, dict):
                continue
            citations.append(
                {
                    "finding_index": f_index,
                    "evidence_index": e_index,
                    "key": finding.get("key"),
                    **evidence,
                }
            )
    return citations


def verify_quotes(payload: Any) -> dict[str, Any]:
    """Verify every citation quote against supplied document text.

    The payload may contain ``documents`` and ``findings`` (with ``evidence``
    lists) or ``handoffs``. Each evidence item can supply ``quote`` or a
    locator starting with ``quote:``. A repeated quote with no explicit
    location is reported as ambiguous.
    """
    documents = _documents(payload)
    docs_by_id = {str(d.get("document_id")): d for d in documents if d.get("document_id") is not None}
    results: list[dict[str, Any]] = []
    counts = {key: 0 for key in STATUS_KEYS}
    citations = _extract_citations(payload)
    for citation in citations:
        document_id = citation.get("document_id")
        raw_locator = citation.get("locator")
        locator: str = raw_locator if isinstance(raw_locator, str) else ""
        quote = citation.get("quote")
        if not isinstance(quote, str):
            quote = locator[len("quote:"):] if locator.startswith("quote:") else None
        base = {
            "document_id": document_id,
            "locator": locator,
            "quote": quote,
            "key": citation.get("key"),
            "finding_index": citation.get("finding_index"),
            "evidence_index": citation.get("evidence_index"),
        }
        if quote is None or not quote.strip():
            counts["paraphrased_or_unsupported"] += 1
            results.append({**base, "status": "paraphrased_or_unsupported", "reason": "no exact quotation supplied"})
            continue
        if len(quote) > MAX_QUOTE_LENGTH:
            counts["overlong"] += 1
            results.append({**base, "status": "overlong", "reason": f"quote exceeds {MAX_QUOTE_LENGTH} characters"})
            continue
        doc = docs_by_id.get(str(document_id)) if document_id is not None else None
        if doc is None:
            counts["missing_document"] += 1
            results.append({**base, "status": "missing_document", "reason": "document_id is not in supplied documents"})
            continue
        state = doc.get("state")
        if state in ("missing", "unreadable", "unavailable"):
            counts["missing"] += 1
            results.append({**base, "status": "missing", "reason": f"document state is {state}; text is not readable"})
            continue
        page_text, page_error = _page_scope(doc, locator)
        if page_error:
            counts["missing"] += 1
            results.append({**base, "status": "missing", "reason": page_error})
            continue
        text = page_text if page_text is not None else doc.get("text")
        if not isinstance(text, str):
            pages = doc.get("pages")
            if isinstance(pages, list):
                readable: list[str] = []
                for page in pages:
                    if isinstance(page, dict):
                        page_text_value = page.get("text")
                        if isinstance(page_text_value, str):
                            readable.append(page_text_value)
                if readable:
                    text = "\n".join(readable)
        if not isinstance(text, str):
            counts["missing_document"] += 1
            results.append({**base, "status": "missing_document", "reason": "document has no supplied text"})
            continue
        exact_count = _count_occurrences(text, quote)
        normalized_quote = _normalise_ws(quote)
        normalized_text = _normalise_ws(text)
        normalized_count = _count_occurrences(normalized_text, normalized_quote) if exact_count == 0 else 0
        locator_has_location = bool(locator and not locator.startswith("quote:") and _HAS_LOCATION_RE.search(locator))
        if page_text is not None:
            locator_has_location = True
        if exact_count > 0:
            if exact_count > 1 and not locator_has_location:
                counts["ambiguous"] += 1
                results.append(
                    {
                        **base,
                        "status": "ambiguous",
                        "reason": f"quote occurs {exact_count} times and no page or clause locator was supplied",
                        "occurrences": exact_count,
                    }
                )
            elif exact_count > 1 and locator_has_location:
                counts["ambiguous"] += 1
                results.append(
                    {
                        **base,
                        "status": "ambiguous",
                        "reason": f"quote occurs {exact_count} times in the located scope",
                        "occurrences": exact_count,
                    }
                )
            else:
                counts["matched_exact"] += 1
                results.append({**base, "status": "matched_exact", "reason": "exact quote found", "occurrences": 1})
        elif normalized_count > 0:
            if normalized_count > 1 and not locator_has_location:
                counts["ambiguous"] += 1
                results.append(
                    {
                        **base,
                        "status": "ambiguous",
                        "reason": f"whitespace-normalised quote occurs {normalized_count} times and no locator was supplied",
                        "occurrences": normalized_count,
                    }
                )
            else:
                counts["matched_normalized"] += 1
                results.append(
                    {
                        **base,
                        "status": "matched_normalized",
                        "reason": "quote found after whitespace normalisation only",
                        "occurrences": normalized_count,
                    }
                )
        else:
            counts["missing"] += 1
            reason = "quote not found in supplied text (exact or whitespace-normalised)"
            if locator:
                reason += f"; locator was {locator[:120]}"
            results.append({**base, "status": "missing", "reason": reason})

    problems = sum(counts[key] for key in STATUS_KEYS if key not in ("matched_exact", "matched_normalized"))
    return {
        "status": "ok" if problems == 0 and len(results) > 0 else ("ok" if not citations else "review_required"),
        "citations": results,
        "counts": {**counts, "total": len(results)},
        "max_quote_length": MAX_QUOTE_LENGTH,
        "exact_and_normalized_only": True,
        "note": "Checks supplied text only. It does not authenticate sources or give legal advice.",
        **_flags(),
    }
