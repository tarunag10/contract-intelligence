"""Exact-decimal bounded calculations for liability caps and interest."""
from __future__ import annotations

from decimal import Decimal, DecimalException, InvalidOperation, ROUND_HALF_UP
from typing import Any

from .deadlines import parse_iso_date

TWO_PLACES = Decimal("0.01")
# Bounded inputs: every amount, cap and percentage must stay inside this range so
# exact-decimal arithmetic cannot overflow the decimal context.
MAX_AMOUNT = Decimal("1000000000000000")
# Longest date span accepted by the interest illustration (about 274 years).
MAX_INTEREST_DAYS = 100_000


def _decimal(value: Any, name: str, *, non_negative: bool = True) -> Decimal:
    if isinstance(value, bool):
        raise ValueError(f"{name} must be a number, not a boolean")
    if isinstance(value, Decimal):
        result = value
    elif isinstance(value, (int, float, str)):
        text = str(value).strip()
        if not text:
            raise ValueError(f"{name} must not be empty")
        try:
            result = Decimal(text)
        except InvalidOperation as exc:
            raise ValueError(f"{name} is not a valid decimal: {value!r}") from exc
    else:
        raise ValueError(f"{name} must be a number or decimal string")
    if not result.is_finite():
        raise ValueError(f"{name} must be finite")
    if abs(result) > MAX_AMOUNT:
        raise ValueError(f"{name} exceeds the bounded limit of {MAX_AMOUNT}")
    if non_negative and result < 0:
        raise ValueError(f"{name} must not be negative")
    return result


def _money(value: Decimal) -> str:
    try:
        quantised = value.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
    except DecimalException as exc:
        raise ValueError("amount is outside the bounded calculation range") from exc
    return format(quantised, "f")


def liability_cap(contract_value: Any, cap: Any, claims: int, basis: str) -> dict[str, Any]:
    """Bounded cap arithmetic. Not an admission, approval or legal opinion.

    ``cap`` is an explicit amount or a percentage of ``contract_value`` written
    with a trailing ``%`` (for example ``"100%"``). ``basis`` is ``per-claim``
    or ``aggregate``.
    """
    value = _decimal(contract_value, "contract_value")
    if isinstance(claims, bool) or not isinstance(claims, int) or claims < 0:
        raise ValueError("claims must be a non-negative integer")
    if claims > 1_000_000:
        raise ValueError("claims exceeds the bounded limit of 1000000")
    if basis not in ("per-claim", "aggregate"):
        raise ValueError("basis must be 'per-claim' or 'aggregate'")

    raw_cap = str(cap).strip()
    if raw_cap.endswith("%"):
        percentage = _decimal(raw_cap[:-1], "cap percentage")
        if percentage > 1000:
            raise ValueError("cap percentage is outside the bounded range")
        try:
            cap_amount = (value * percentage / Decimal("100")).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
        except DecimalException as exc:
            raise ValueError("cap amount is outside the bounded calculation range") from exc
        cap_basis = f"{percentage}% of contract value"
    else:
        cap_amount = _decimal(cap, "cap")
        cap_basis = "explicit amount"

    if basis == "per-claim":
        worst_case_total = cap_amount * claims
        method = "Each of N claims is capped at the cap amount; total is cap x claims."
    else:
        worst_case_total = min(cap_amount, cap_amount * claims) if claims > 0 else Decimal("0")
        method = "A single aggregate pool caps the total of all claims at the cap amount."
    if claims == 0 and basis == "aggregate":
        worst_case_total = Decimal("0")

    return {
        "basis": basis,
        "contract_value": _money(value),
        "cap_amount": _money(cap_amount),
        "cap_basis": cap_basis,
        "claims": claims,
        "maximum_total_illustration": _money(worst_case_total),
        "method": method,
        "assumptions": [
            "All claims are assumed to fall within the same cap and no carve-out, exclusion, tax, interest or insurance applies.",
            "Amounts use the same currency and are not converted.",
            "The wording of the cap, set-off, aggregation and claim definitions governs; a lawyer must confirm.",
        ],
        "human_review_required": True,
        "approval_or_admission": False,
    }


def _year_basis(day_count: str) -> int:
    normalised = day_count.strip().lower()
    if normalised in ("actual/365", "365"):
        return 365
    if normalised in ("actual/366", "366"):
        return 366
    if normalised in ("actual/360", "360"):
        return 360
    raise ValueError("day_count must be actual/365, actual/366 or actual/360")


def interest(
    principal: Any,
    rate: Any,
    start: str,
    end: str,
    basis: str,
    day_count: str,
) -> dict[str, Any]:
    """Exact-decimal interest illustration under explicit assumptions."""
    principal_amount = _decimal(principal, "principal")
    raw_rate = str(rate).strip()
    if raw_rate.endswith("%"):
        rate_decimal = _decimal(raw_rate[:-1], "rate percentage") / Decimal("100")
    else:
        rate_decimal = _decimal(rate, "rate")
    if rate_decimal > Decimal("10"):
        raise ValueError("rate appears outside the bounded range (maximum 1000%)")
    from_date = parse_iso_date(start)
    to_date = parse_iso_date(end)
    if to_date < from_date:
        raise ValueError("end date must not be before start date")
    if basis not in ("simple", "daily"):
        raise ValueError("basis must be 'simple' or 'daily'")
    year_days = _year_basis(day_count)
    days = (to_date - from_date).days
    if days > MAX_INTEREST_DAYS:
        raise ValueError(f"date span exceeds the bounded limit of {MAX_INTEREST_DAYS} days")

    try:
        if basis == "simple":
            amount = principal_amount * rate_decimal * Decimal(days) / Decimal(year_days)
            method = "Simple interest: principal x rate x days / year basis."
        else:
            # Daily compounding over whole days, rounded to two decimals at the end.
            growth = (Decimal("1") + rate_decimal / Decimal(year_days)) ** days
            amount = principal_amount * (growth - Decimal("1"))
            method = "Daily compounding: principal x ((1 + rate/year_days)^days - 1)."
        amount = amount.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
        total = (principal_amount + amount).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
    except DecimalException as exc:
        raise ValueError("interest result is outside the bounded calculation range; check the rate, period and day count") from exc

    return {
        "basis": basis,
        "principal": _money(principal_amount),
        "rate": format(rate_decimal, "f"),
        "rate_percent": format((rate_decimal * 100).normalize(), "f"),
        "from_date": from_date.isoformat(),
        "to_date": to_date.isoformat(),
        "days": days,
        "day_count": day_count,
        "year_days": year_days,
        "interest_amount": _money(amount),
        "total_with_principal": _money(total),
        "method": method,
        "assumptions": [
            "A 365/366/360-day year basis is used as supplied; no leap-year or actual/actual adjustment is inferred.",
            "No statutory interest, late-payment compensation, tax, fees or rounding rules in the contract are applied.",
            "A rate without a % sign is treated as a decimal fraction (0.08 means 8%).",
            "Contractual and statutory interest may overlap; a lawyer must check the clause and applicable statute.",
        ],
        "human_review_required": True,
        "approval_or_admission": False,
    }
