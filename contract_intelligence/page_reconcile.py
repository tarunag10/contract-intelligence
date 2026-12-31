"""Bounded, offline triage of supplied native and OCR readings by physical page."""
from __future__ import annotations

from hashlib import sha256
import math
import re
from typing import Any

_MIN_CONFIDENCE = 90
_MAX_PAGES = 500
_MAX_TEXT = 500000
_SIGNALS = {
    "negation": re.compile(r"\b(?:not|never|no|neither|nor|without|unless|except|cannot|\w+n['’]t)\b", re.I),
    "number": re.compile(r"[+−-]?\d+(?:[.,:/-]\d+)*%?"),
    "currency": re.compile(r"[£€$₹¥₩₽₺₫₱₪]|(?<![a-z])(?:GBP|EUR|USD|AED|INR|SGD|AUD|CAD|CHF|JPY|HKD|SAR|CNY)(?![a-z])", re.I),
}


def _index(rows: Any, count: int, ocr: bool) -> dict[int, dict[str, Any]]:
    keys = {"page", "text", "confidence"} if ocr else {"page", "text"}
    if not isinstance(rows, list) or len(rows) > count:
        raise ValueError("Expected a bounded page list")
    result = {}
    for row in rows:
        if not isinstance(row, dict) or set(row) != keys:
            raise ValueError("Unexpected page fields")
        number, text = row["page"], row["text"]
        if type(number) is not int or not 1 <= number <= count or number in result:
            raise ValueError("Invalid or duplicate physical page")
        if not isinstance(text, str) or len(text) > 50000 or "\x00" in text:
            raise ValueError("Expected bounded page text")
        confidence = row.get("confidence")
        if confidence is not None and (type(confidence) not in (int, float) or not 0 <= confidence <= 100
                                       or not math.isfinite(confidence)):
            raise ValueError("Supply a confidence percentage or null")
        result[number] = row
    return result


def _digest(row: dict[str, Any] | None) -> str | None:
    return sha256(row["text"].encode()).hexdigest() if row is not None else None


def _differences(left: str, right: str) -> list[str]:
    if left.split() == right.split():
        return []
    issues = ["text_mismatch"]
    for name, pattern in _SIGNALS.items():
        if pattern.findall(left) != pattern.findall(right):
            issues.append(name + "_mismatch")
    return issues


def reconcile(payload: dict[str, Any]) -> dict[str, Any]:
    """Treat absent pages as blockers. Never infer which supplied reading prevails."""
    if payload == {"action": "example"}:
        return {
            "document_id": "Sample-MSA-v1", "source_sha256": sha256(b"synthetic fixture only").hexdigest(),
            "page_count": 3,
            "native": [{"page": 1, "text": "1. Scope of services."},
                       {"page": 2, "text": "Fees shall not exceed GBP 10,000."}],
            "ocr": [{"page": 1, "text": "1. Scope of services.", "confidence": 96},
                    {"page": 2, "text": "Fees shall exceed USD 100,000.", "confidence": 99},
                    {"page": 3, "text": "Appendix", "confidence": 67}],
        }
    if not isinstance(payload, dict) or set(payload) != {"document_id", "source_sha256", "page_count", "native", "ocr"}:
        raise ValueError("Supply document_id, source_sha256, page_count, native and ocr")
    doc, digest, count = payload["document_id"], payload["source_sha256"], payload["page_count"]
    if not isinstance(doc, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}", doc):
        raise ValueError("Invalid document ID")
    if not isinstance(digest, str) or not re.fullmatch("[a-f0-9]{64}", digest):
        raise ValueError("Expected a lower-case source SHA-256 digest")
    if type(count) is not int or not 1 <= count <= _MAX_PAGES:
        raise ValueError("Expected 1 to 500 physical pages")
    native = _index(payload["native"], count, False)
    ocr = _index(payload["ocr"], count, True)
    if sum(len(row["text"]) for source in (native, ocr) for row in source.values()) > _MAX_TEXT:
        raise ValueError("Combined text exceeds 500,000 characters")
    pages = []
    blockers: list[str] = []
    for number in range(1, count + 1):
        locator = f"{doc}, p.{number}"
        a, b = native.get(number), ocr.get(number)
        issues = []
        for label, item in (("native", a), ("ocr", b)):
            if item is None:
                issues.append("missing_" + label)
            elif not item["text"].strip():
                issues.append("unreadable_" + label)
            elif "\ufffd" in item["text"]:
                issues.append("replacement_character_" + label)
        confidence = b["confidence"] if b else None
        if b is not None:
            if confidence is None:
                issues.append("confidence_unknown")
            elif confidence < _MIN_CONFIDENCE:
                issues.append("low_confidence")
        if a and b and a["text"].strip() and b["text"].strip():
            issues.extend(_differences(a["text"], b["text"]))
        blockers.extend(f"{locator}: {code}" for code in issues)
        pages.append({"page": number, "locator": locator, "issues": issues,
                      "native_sha256": _digest(a), "ocr_sha256": _digest(b), "confidence": confidence,
                      "status": "blocked" if issues else "matching_candidates"})
    return {"document_id": doc, "source_sha256": digest, "page_count": count, "pages": pages,
            "confidence_threshold": _MIN_CONFIDENCE, "status": "blocked" if blockers else "ok",
            "blockers": blockers, "authoritative_text": None, "human_approval_required": True,
            "external_action_authorised": False, "draft_only": True,
            "note": "Supplied readings and scores only. Inspect every original page. Agreement cannot establish accuracy."}
