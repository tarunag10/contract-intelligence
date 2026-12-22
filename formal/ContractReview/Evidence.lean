/- Evidence states for the narrow ContractReview model.

   This file models supplied evidence status labels only. It does not prove
   that evidence is true, complete, authentic, or sufficient for any legal
   conclusion. -/
namespace ContractReview

inductive Evidence where
  | confirmed
  | missing
  | unknown
  | contradictory
  deriving DecidableEq, Repr

/-- `ok` is true only for `confirmed`. -/
def Evidence.ok : Evidence → Bool
  | .confirmed => true
  | .missing => false
  | .unknown => false
  | .contradictory => false

/-- Parse exactly the enumerated status labels. -/
def Evidence.parse : String → Option Evidence
  | "confirmed" => some .confirmed
  | "missing" => some .missing
  | "unknown" => some .unknown
  | "contradictory" => some .contradictory
  | _ => none

/-- True when the list is empty or every item is confirmed.
    Non-empty clause evidence is checked separately in `Review.lean`. -/
def allConfirmed : List Evidence → Bool
  | [] => true
  | e :: rest => e.ok && allConfirmed rest

theorem allConfirmed_head (e : Evidence) (rest : List Evidence) :
    allConfirmed (e :: rest) = true ↔ e.ok = true ∧ allConfirmed rest = true := by
  simp [allConfirmed]

theorem allConfirmed_append (xs ys : List Evidence) :
    allConfirmed (xs ++ ys) = (allConfirmed xs && allConfirmed ys) := by
  induction xs with
  | nil => rfl
  | cons x xs ih =>
      simp only [List.cons_append, allConfirmed]
      rw [ih]
      cases x.ok <;> simp [Bool.and_assoc]

end ContractReview
