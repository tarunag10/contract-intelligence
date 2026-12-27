"""Bounded deadline arithmetic. Not a legal conclusion.

Notice, contractual long-stop, limitation and internal target dates stay
separate. Business-day and clear-day calculations require an explicit verified
calendar. Limitation output is an illustration and checklist item only.
"""
from __future__ import annotations

from datetime import date, timedelta
from typing import Any


SUPPORTED_RANGE_NOTE = "the supported calendar range (years 1 to 9999)"


def parse_iso_date(value: str) -> date:
    if not isinstance(value, str) or len(value) != 10:
        raise ValueError("date must be an ISO date YYYY-MM-DD")
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"invalid ISO date: {value!r}") from exc


def _shift_days(start: date, days: int, label: str) -> date:
    """Add days to a date, reporting an out-of-range result as a ValueError."""
    try:
        return start + timedelta(days=days)
    except OverflowError as exc:
        raise ValueError(
            f"{label} {days} day(s) from {start.isoformat()} falls outside {SUPPORTED_RANGE_NOTE}"
        ) from exc


def load_calendar(calendar: Any) -> dict[str, Any]:
    """Validate an explicit verified calendar."""
    if not isinstance(calendar, dict):
        raise ValueError("a verified calendar object is required for this basis")
    if calendar.get("verified") is not True:
        raise ValueError("calendar must be explicitly verified")
    verified_on = calendar.get("verified_on")
    if verified_on is not None:
        parse_iso_date(verified_on)
    weekend = calendar.get("weekend_days", [5, 6])
    if not isinstance(weekend, list) or any(not isinstance(d, int) or isinstance(d, bool) or not 0 <= d <= 6 for d in weekend):
        raise ValueError("calendar.weekend_days must be a list of weekday integers 0-6 (Monday=0)")
    holidays = calendar.get("holidays", [])
    if not isinstance(holidays, list):
        raise ValueError("calendar.holidays must be a list of ISO dates")
    parsed_holidays = {parse_iso_date(h) for h in holidays}
    return {
        "calendar_id": calendar.get("calendar_id", "unnamed"),
        "verified": True,
        "verified_on": verified_on,
        "weekend_days": set(weekend),
        "holidays": parsed_holidays,
        "jurisdiction": calendar.get("jurisdiction", "unspecified"),
    }


def _is_business_day(day: date, cal: dict[str, Any]) -> bool:
    return day.weekday() not in cal["weekend_days"] and day not in cal["holidays"]


def add_days(trigger: str, days: int, basis: str, calendar: Any = None) -> dict[str, Any]:
    """Compute a bounded notice-period date from a trigger date.

    * ``calendar``: adds N calendar days to the trigger date.
    * ``clear-days``: counts N whole days after the trigger date. Requires a
      verified calendar; non-business days still count but are reported.
    * ``business-days``: counts N business days after the trigger date (trigger
      day excluded). Requires a verified calendar.
    """
    if isinstance(days, bool) or not isinstance(days, int) or days < 0:
        raise ValueError("days must be a non-negative integer")
    if days > 100_000:
        raise ValueError("days exceeds the bounded limit of 100000")
    trigger_date = parse_iso_date(trigger)
    if basis not in ("calendar", "clear-days", "business-days"):
        raise ValueError("basis must be calendar, clear-days or business-days")

    assumptions = [
        "Arithmetic starts from the supplied trigger date; the trigger date itself is not counted when counting forward.",
        "This is a bounded calculation, not a legal conclusion on when a notice is served or a period expires.",
    ]
    if basis == "calendar":
        deadline = _shift_days(trigger_date, days, "deadline")
        return {
            "basis": basis,
            "trigger_date": trigger_date.isoformat(),
            "days": days,
            "deadline": deadline.isoformat(),
            "calendar_required": False,
            "calendar_verified": None,
            "assumptions": assumptions,
            "human_review_required": True,
            "legal_conclusion": False,
        }

    cal = load_calendar(calendar)
    if basis == "clear-days":
        deadline = _shift_days(trigger_date, days, "deadline")
        note = (
            "Clear days are counted as N whole days after the trigger date; verify the clause's own "
            "counting rule, deemed receipt and whether the deadline day is excluded."
        )
        return {
            "basis": basis,
            "trigger_date": trigger_date.isoformat(),
            "days": days,
            "deadline": deadline.isoformat(),
            "calendar_id": cal["calendar_id"],
            "calendar_verified": True,
            "calendar_verified_on": cal["verified_on"],
            "assumptions": assumptions + [note],
            "human_review_required": True,
            "legal_conclusion": False,
        }

    current = trigger_date
    remaining = days
    while remaining > 0:
        try:
            current += timedelta(days=1)
        except OverflowError as exc:
            raise ValueError(
                f"business-day deadline from {trigger_date.isoformat()} falls outside {SUPPORTED_RANGE_NOTE}"
            ) from exc
        if _is_business_day(current, cal):
            remaining -= 1
    return {
        "basis": basis,
        "trigger_date": trigger_date.isoformat(),
        "days": days,
        "deadline": current.isoformat(),
        "calendar_id": cal["calendar_id"],
        "calendar_verified": True,
        "calendar_verified_on": cal["verified_on"],
        "assumptions": assumptions
        + [
            "Business days use the supplied verified calendar's weekend days and holiday list.",
            "A verified calendar for another year or jurisdiction does not apply here.",
        ],
        "human_review_required": True,
        "legal_conclusion": False,
    }


def _add_years(day: date, years: int) -> date:
    try:
        return day.replace(year=day.year + years)
    except ValueError:
        # 29 February in a non-leap target year maps to 28 February in this illustration only.
        try:
            return day.replace(year=day.year + years, day=28)
        except ValueError as exc:
            raise ValueError(
                f"limitation date {years} year(s) after {day.isoformat()} falls outside {SUPPORTED_RANGE_NOTE}"
            ) from exc


def limitation(
    claim_type: str,
    accrual_date: str,
    instrument: str,
    basis: str = "calendar",
) -> dict[str, Any]:
    """Produce a limitation-date illustration and checklist item, never a final conclusion."""
    if not isinstance(claim_type, str) or not claim_type.strip():
        raise ValueError("claim_type must be a non-empty string")
    if instrument not in ("simple", "deed"):
        raise ValueError("instrument must be 'simple' or 'deed'")
    if basis not in ("calendar",):
        raise ValueError("limitation illustration supports only the 'calendar' basis for year arithmetic")
    accrual = parse_iso_date(accrual_date)
    if instrument == "simple":
        years = 6
        reference = "Limitation Act 1980 s.5 (simple contract)"
        rule_id = "r-limitation-simple"
    else:
        years = 12
        reference = "Limitation Act 1980 s.8 (specialty/deed)"
        rule_id = "r-limitation-deed"
    deadline = _add_years(accrual, years)
    return {
        "status": "illustration_only",
        "claim_type": claim_type,
        "instrument": instrument,
        "accrual_date": accrual.isoformat(),
        "years": years,
        "limitation_date_illustration": deadline.isoformat(),
        "rule_id": rule_id,
        "authority_reference": reference,
        "authority_verification": "UNVERIFIED AT POINT OF USE — check the current Limitation Act 1980 and case law at point of use.",
        "checklist": [
            "Confirm the actual cause of action and when it accrued on the facts.",
            "Confirm whether the instrument is a simple contract or a deed/specialty, and that execution was valid.",
            "Check exceptions, disability, concealment, fraud, acknowledgment, part payment and any statutory modification.",
            "Check whether a contractual limitation or notice condition applies separately.",
            "Check any counterclaim, set-off, contribution or third-party limitation period.",
        ],
        "human_review_required": True,
        "legal_conclusion": False,
        "note": "This arithmetic is an illustration, not a legal opinion. A qualified lawyer must confirm the limitation position.",
    }
