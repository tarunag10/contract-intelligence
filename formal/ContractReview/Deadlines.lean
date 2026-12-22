/- Abstract calendar-day arithmetic for the ContractReview model.

   A real notice, contractual long-stop, or limitation calculation requires a
   verified calendar and a verified legal trigger date. This file proves only
   properties of natural-number day offsets. -/
namespace ContractReview

/-- Offset `offset` natural days after `trigger`. -/
def dayAfter (trigger offset : Nat) : Nat := trigger + offset

/-- A zero offset does not move the trigger day. -/
theorem dayAfter_zero (trigger : Nat) : dayAfter trigger 0 = trigger := by
  simp [dayAfter]

/-- A modelled result is never before its trigger day. -/
theorem not_before_trigger (trigger offset : Nat) :
    trigger ≤ dayAfter trigger offset := by
  simpa [dayAfter] using Nat.le_add_right trigger offset

/-- Shifting both the trigger and the result by the same amount preserves
    the offset relation. -/
theorem dayAfter_shift (trigger offset shift : Nat) :
    dayAfter (trigger + shift) offset = dayAfter trigger offset + shift := by
  unfold dayAfter
  omega

end ContractReview
