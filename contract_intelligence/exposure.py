"""Bounded shared-pool arithmetic on supplied classifications and integer minor units."""
from __future__ import annotations

import re
from typing import Any

_MAX_AMOUNT = 10**12
_MAX_DAY = 10**7


def _natural(value: Any, limit: int) -> int:
    if type(value) is not int or not 0 <= value <= limit:
        raise ValueError(f"Expected an integer between 0 and {limit}")
    return value


def _rows(value: Any, fields: set[str]) -> list[dict[str, Any]]:
    if not isinstance(value, list) or len(value) > 100 or any(
            not isinstance(row, dict) or set(row) != fields for row in value):
        raise ValueError("Expected at most 100 entries with " + ", ".join(sorted(fields)))
    return value


def calculate(payload: dict[str, Any]) -> dict[str, Any]:
    """Apply one nested sublimit and a half-open paid-fee window in input order."""
    if payload == {"action": "example"}:
        return {
            "currency": "GBP", "window_start": 0, "window_end": 365,
            "fees": [{"day": 0, "amount": 10000}, {"day": 365, "amount": 80000}],
            "floor": 60000, "subcap": 30000,
            "claims": [{"kind": "nested", "amount": 50000}, {"kind": "excluded", "amount": 45000},
                       {"kind": "ordinary", "amount": 80000}],
            "renewal_day": 365, "notice_days": 30,
        }
    fields = {"currency", "window_start", "window_end", "fees", "floor", "subcap",
              "claims", "renewal_day", "notice_days"}
    if not isinstance(payload, dict) or set(payload) != fields:
        raise ValueError("Expected exactly " + ", ".join(sorted(fields)))
    currency = payload["currency"]
    if not isinstance(currency, str) or not re.fullmatch("[A-Z]{3}", currency):
        raise ValueError("Use a single uppercase three-letter currency label")
    lo, hi, renewal, notice = (_natural(payload[key], _MAX_DAY) for key in
                               ("window_start", "window_end", "renewal_day", "notice_days"))
    if lo >= hi:
        raise ValueError("Expected a nonempty half-open fee window")
    fees = _rows(payload["fees"], {"day", "amount"})
    total = 0
    for row in fees:
        amount = _natural(row["amount"], _MAX_AMOUNT)
        if lo <= _natural(row["day"], _MAX_DAY) < hi:
            total += amount
    remaining = aggregate = max(_natural(payload["floor"], _MAX_AMOUNT), total)
    sub = subcap = _natural(payload["subcap"], _MAX_AMOUNT)
    outside = 0
    allocations = []
    claims = _rows(payload["claims"], {"kind", "amount"})
    for index, claim in enumerate(claims, 1):
        kind = claim["kind"]
        amount = _natural(claim["amount"], _MAX_AMOUNT)
        if kind not in ("ordinary", "nested", "excluded"):
            raise ValueError("Classify each claim as ordinary, nested or excluded")
        if kind == "excluded":
            outside += amount
            applied = None
        else:
            applied = min(amount, remaining)
            if kind == "nested":
                applied = min(applied, sub)
                sub -= applied
            remaining -= applied
        allocations.append({"index": index, "kind": kind, "amount": amount, "applied": applied,
                            "remaining": remaining, "subcap_remaining": sub})
    blockers = ["notice_precedes_epoch"] if renewal < notice else []
    return {
        "status": "blocked" if blockers else "ok", "blockers": blockers,
        "currency": currency, "fee_total": total, "aggregate": aggregate, "remaining": remaining,
        "subcap_remaining": sub, "nested_total": subcap - sub, "covered_total": aggregate - remaining,
        "excluded_total": outside, "allocations": allocations,
        "notice_cutoff": None if blockers else renewal - notice,
        "draft_only": True, "human_approval_required": True, "external_action_authorised": False,
        "note": "Integer minor units and abstract days. Excluded amounts are unassessed, not awards. "
                "No determination of liability, coverage, recovery, dates of service or permission to act.",
    }
