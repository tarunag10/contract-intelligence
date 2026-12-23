"""M01 bilateral cap proposals. Supplied whole-pound assumptions only."""
from typing import Any

from .fallback_positions import DRAFT_FLAGS

_AMOUNTS = ("paid_gbp", "floor_gbp", "claim_gbp", "prior_gbp")


def _pool(cap: int, prior: int, claim: int) -> dict[str, int]:
    remaining = max(0, cap - prior)
    within = min(claim, remaining)
    return {
        "cap_gbp": cap,
        "remaining_gbp": remaining,
        "within_cap_gbp": within,
        "above_cap_gbp": claim - within,
        "prior_excess_gbp": max(0, prior - cap),
    }


def negotiate_cap(data: dict[str, Any]) -> dict[str, Any]:
    """Compare one aggregate paid-fees pool with a floor, then draft for the specified side."""
    if not isinstance(data, dict) or set(data) != {"role", *_AMOUNTS}:
        raise ValueError("Exactly role, paid_gbp, floor_gbp, claim_gbp and prior_gbp are required")
    role = data["role"]
    if role not in ("customer", "supplier"):
        raise ValueError("role must be customer or supplier")
    for field in _AMOUNTS:
        if type(data[field]) is not int or not 0 <= data[field] <= 2**63 - 1:
            raise ValueError(f"{field} must be a non-negative whole GBP amount within signed 64-bit range")

    paid, floor, claim, prior = (data[k] for k in _AMOUNTS)
    base = _pool(paid, prior, claim)
    protected = _pool(max(paid, floor), prior, claim)
    floor_text = f"GBP {floor:,}"
    increase = protected["within_cap_gbp"] - base["within_cap_gbp"]
    effect = (
        f"The floor brings an additional GBP {increase:,} of this claim within the illustration."
        if increase else "The floor produces no increase in the amount of this claim within the illustration."
    )
    warnings = []
    if prior > paid:
        warnings.append("Prior use exceeds the paid-only ceiling. Reconcile the pool and measurement date before relying on it.")
    if paid == 0:
        warnings.append("No Charges have been counted. The paid-only calculation leaves no capacity.")
    if floor == 0:
        warnings.append("The supplied zero floor provides no additional protection. Confirm the intended minimum.")

    if role == "customer":
        position = {
            "preferred": f"Seek a minimum aggregate of {floor_text} while retaining any higher paid-fee amount.",
            "acceptable": "Consider a fixed implementation limit if it covers the documented replacement and transition budget.",
            "fallback": "Seek a separate implementation sublimit with an express rule for how it consumes the general pool.",
            "walk_away": "Escalate before conceding if early failure would leave essential replacement costs unfunded.",
            "rationale": (
                f"On the paid-only basis GBP {base['above_cap_gbp']:,} lies above remaining capacity. "
                f"With the proposed floor GBP {protected['above_cap_gbp']:,} lies above it. {effect}"
            ),
            "concession_sought": (
                "Offer one shared pool in exchange for the floor and confirmation that service credits "
                "do not displace remedies for persistent failure."
            ),
            "wording": (
                "8.1 The Supplier's total aggregate liability under this Agreement shall not exceed "
                f"the greater of {floor_text} and the Charges actually paid in the twelve months "
                "preceding the event giving rise to the claim."
            ),
        }
    else:
        position = {
            "preferred": "Keep one aggregate for the entire Agreement, measured once against Charges received.",
            "acceptable": "Consider a fixed floor only after checking pricing, insurance and the maximum combined exposure.",
            "fallback": "Offer a time-limited implementation floor with a documented expiry and no duplicate claim pools.",
            "walk_away": "Escalate any proposal for cumulative uncapped exceptions or a new pool for each claim.",
            "rationale": (
                f"The paid-only pool leaves GBP {base['remaining_gbp']:,} before this claim. "
                f"The proposed floor would leave GBP {protected['remaining_gbp']:,}. {effect} "
                "Fixing the reference event prevents later claims from resetting the pool."
            ),
            "concession_sought": (
                "If a floor is required, seek one aggregate across all orders and credit prior payments "
                "against overlapping claims for the same loss."
            ),
            "wording": (
                "8.1 The Supplier's total aggregate liability for all claims under this Agreement shall not exceed "
                "the Charges actually paid in the twelve months preceding the first event giving rise to any such claim. "
                "The limit applies once for the term of this Agreement and does not reset for subsequent claims."
            ),
        }
    return {
        "role": role, "clause_id": "PB-LIAB-CAP", **position, **DRAFT_FLAGS,
        "mandate_confirmed": False,
        "decision_required": "Obtain the represented party's instructions and legal review before offering or accepting any concession.",
        "assumptions": {k: data[k] for k in _AMOUNTS},
        "calculations": {"paid_only": base, "with_floor": protected},
        "warnings": warnings,
        "limitations": [
            "Fictional M01. The caller supplies Charges actually paid in the preceding twelve months. No dates or receipts are verified.",
            "The supplier fixes the first event. The customer retains the claim event. The illustration assumes the same fee base for both.",
            "One covered claim and prior use of one aggregate. No tax, currency conversion, insurance, exceptions or credits are modelled.",
            "Check Charges, related claims, indemnities, exclusions, service credits and the fee period before using either draft.",
            "These figures illustrate capacity only. No finding of liability, recovery, legal effect or agreed position is made.",
        ],
    }
