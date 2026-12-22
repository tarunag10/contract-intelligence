"""Structural checklist of common contract clause types.

Finding a keyword does not prove that a clause is adequate or enforceable.
The result is a gap list for human review, not a legal completeness opinion.
"""
from __future__ import annotations

import re
from typing import Any

DRAFT_FLAGS = {
    "human_approval_required": True,
    "external_action_authorised": False,
    "draft_only": True,
    "note": "Software check only. Not legal advice and not approval to sign, send, terminate, waive or pay.",
}

CLAUSE_TYPES: list[dict[str, Any]] = [
    {
        "id": "governing_law",
        "label": "Governing law",
        "patterns": [r"governing\s+law", r"governed\s+by\s+the\s+laws?", r"subject\s+to\s+the\s+laws?\s+of"],
    },
    {
        "id": "jurisdiction_dispute",
        "label": "Jurisdiction or dispute resolution",
        "patterns": [r"jurisdiction", r"arbitration", r"dispute\s+resolution", r"courts?\s+of"],
    },
    {
        "id": "notices",
        "label": "Notices",
        "patterns": [r"\bnotices?\b", r"notice\s+(?:shall|must|will)\s+be"],
    },
    {
        "id": "liability_cap",
        "label": "Liability cap",
        "patterns": [r"liability.{0,50}(?:cap|limit|maximum)", r"maximum\s+(?:aggregate\s+)?liability", r"aggregate\s+liability"],
    },
    {
        "id": "indemnity",
        "label": "Indemnity",
        "patterns": [r"indemnif", r"\bindemnity\b"],
    },
    {
        "id": "confidentiality",
        "label": "Confidentiality",
        "patterns": [r"\bconfidential(?:ity| information)?\b"],
    },
    {
        "id": "data_protection",
        "label": "Data protection",
        "patterns": [r"data\s+protection", r"personal\s+data", r"UK\s+GDPR", r"\bGDPR\b"],
    },
    {
        "id": "termination",
        "label": "Termination",
        "patterns": [r"terminat(?:e|ion|ed|ing)", r"\btermination\b"],
    },
    {
        "id": "force_majeure",
        "label": "Force majeure",
        "patterns": [r"force\s+majeure", r"frustrat"],
    },
    {
        "id": "assignment",
        "label": "Assignment or novation",
        "patterns": [r"\bassign(?:ment|s|ed)?\b", r"\bnovat(?:e|ion|ed)?\b"],
    },
    {
        "id": "entire_agreement",
        "label": "Entire agreement",
        "patterns": [r"entire\s+agreement", r"whole\s+agreement"],
    },
    {
        "id": "amendments",
        "label": "Amendments or variation",
        "patterns": [r"\bamend(?:ment|ments|ed|ing)?\b", r"\bvariation\b"],
    },
    {
        "id": "counterparts",
        "label": "Counterparts",
        "patterns": [r"\bcounterparts?\b"],
    },
    {
        "id": "signature_execution",
        "label": "Signature or execution",
        "patterns": [r"\bsigned\b", r"\bsignature\b", r"\bexecuted\b", r"\bexecution\b"],
    },
]


def _documents(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [d for d in payload if isinstance(d, dict)]
    if isinstance(payload, dict) and isinstance(payload.get("documents"), list):
        return [d for d in payload["documents"] if isinstance(d, dict)]
    return []


def _quote_at(text: str, start: int, end: int) -> str:
    left = max(0, start - 80)
    right = min(len(text), end + 160)
    quote = text[left:right].replace("\n", " ").strip()
    return quote[:500]


def check_completeness(payload: Any) -> dict[str, Any]:
    """Report which standard clause types appear and which are absent."""
    documents = _documents(payload)
    required = payload.get("required_types") if isinstance(payload, dict) and isinstance(payload.get("required_types"), list) else None
    selected = [t for t in CLAUSE_TYPES if not required or t["id"] in {str(r) for r in required}]
    found: list[dict[str, Any]] = []
    found_ids: set[str] = set()
    gaps: list[dict[str, Any]] = []
    unreadable: list[str] = []

    for d_index, doc in enumerate(documents):
        doc_id = str(doc.get("document_id", f"doc-{d_index + 1}"))
        state = doc.get("state")
        text = doc.get("text")
        if state in ("missing", "unreadable", "unavailable") or not isinstance(text, str) or not text.strip():
            unreadable.append(doc_id)
            gaps.append(
                {
                    "document_id": doc_id,
                    "status": "unreadable" if state in ("unreadable", "unavailable") else "missing",
                    "confidence": "unverified",
                    "reason": "Document is missing or has no readable text; clause types cannot be checked.",
                }
            )
            continue
        for clause_type in selected:
            if clause_type["id"] in found_ids:
                continue
            for pattern in clause_type["patterns"]:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    line_no = text.count("\n", 0, match.start()) + 1
                    found.append(
                        {
                            "clause_type": clause_type["id"],
                            "label": clause_type["label"],
                            "document_id": doc_id,
                            "locator": f"line:{line_no}",
                            "char_start": match.start(),
                            "char_end": match.end(),
                            "quote": _quote_at(text, match.start(), match.end()),
                            "match_type": "keyword_match",
                            "confidence": "high" if not unreadable else "medium",
                        }
                    )
                    found_ids.add(clause_type["id"])
                    break

    missing = [t for t in selected if t["id"] not in found_ids]
    readable_count = len(documents) - len(unreadable)
    missing_confidence = "unverified" if readable_count <= 0 else ("medium" if len(found) > 0 else "low")
    missing_out = [
        {
            "clause_type": t["id"],
            "label": t["label"],
            "confidence": missing_confidence,
            "reason": (
                "No readable document text was supplied."
                if readable_count <= 0
                else "No keyword match was found in the readable supplied text. The clause may use different wording or be absent."
            ),
        }
        for t in missing
    ]
    counts = {
        "documents": len(documents),
        "readable_documents": readable_count,
        "unreadable_documents": len(unreadable),
        "types_checked": len(selected),
        "found": len(found),
        "missing": len(missing),
        "gaps": len(gaps),
    }
    return {
        "status": "ok" if not missing and not gaps else "review_required",
        "found": found,
        "missing": missing_out,
        "gaps": gaps,
        "counts": counts,
        "confidence_scale": ["high", "medium", "low", "unverified"],
        "note": "Keyword presence check only. It does not judge clause quality, enforceability or legal completeness.",
        **DRAFT_FLAGS,
    }
