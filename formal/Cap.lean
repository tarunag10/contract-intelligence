/- A narrow research model, not a contract or legal conclusion.
   Assumption: claim and cap are non-negative amounts in the same minor unit;
   the cap is applicable and no exception, aggregation or other rule applies. -/
def cappedClaim (claim cap : Nat) : Nat := min claim cap

-- This theorem checks a mathematical property of the definition above only.
theorem cappedClaim_le_cap (claim cap : Nat) : cappedClaim claim cap ≤ cap := by
  exact Nat.min_le_right claim cap
