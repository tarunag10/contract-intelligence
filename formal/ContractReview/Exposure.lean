/- Ordered claims against a single pool with a nested sublimit.
   The classification and the contractual period are supplied assumptions.
   Excluded claims are recorded separately and never valued as payments. -/
namespace ContractReview.Exposure

inductive Kind where
  | ordinary
  | nested
  | excluded
  deriving DecidableEq

structure Pool where
  remaining : Nat
  subcap : Nat
  paid : Nat
  nestedPaid : Nat
  outside : Nat
  deriving DecidableEq

def payment (s : Pool) (k : Kind) (amount : Nat) : Nat :=
  match k with
  | .ordinary => min amount s.remaining
  | .nested => min amount (min s.remaining s.subcap)
  | .excluded => 0

def step (s : Pool) (claim : Kind × Nat) : Pool :=
  let p := payment s claim.1 claim.2
  let n := if claim.1 = .nested then p else 0
  { remaining := s.remaining - p
    subcap := s.subcap - n
    paid := s.paid + p
    nestedPaid := s.nestedPaid + n
    outside := s.outside + if claim.1 = .excluded then claim.2 else 0 }

def settle (s : Pool) : List (Kind × Nat) → Pool
  | [] => s
  | c :: cs => settle (step s c) cs

theorem payment_bounds (s : Pool) (k : Kind) (a : Nat) :
    payment s k a ≤ a ∧ payment s k a ≤ s.remaining := by
  cases k <;> simp only [payment] <;> omega

theorem nested_bound (s : Pool) (a : Nat) :
    payment s .nested a ≤ s.subcap := by
  simp only [payment]
  omega

theorem excluded_preserves (s : Pool) (a : Nat) :
    step s (.excluded, a) = { s with outside := s.outside + a } := by
  simp [step, payment]

theorem ordinary_preserves_subcap (s : Pool) (a : Nat) :
    (step s (.ordinary, a)).subcap = s.subcap := by
  simp [step]

theorem conservation (s : Pool) (cs : List (Kind × Nat)) :
    (settle s cs).paid + (settle s cs).remaining = s.paid + s.remaining ∧
    (settle s cs).nestedPaid + (settle s cs).subcap = s.nestedPaid + s.subcap := by
  induction cs generalizing s with
  | nil => simp [settle]
  | cons c cs ih =>
    obtain ⟨k, a⟩ := c
    simp only [settle]
    rw [(ih (step s (k, a))).1, (ih (step s (k, a))).2]
    cases k <;> simp [step, payment] <;> omega

theorem aggregate_bounds (cap subcap : Nat) (cs : List (Kind × Nat)) :
    (settle ⟨cap, subcap, 0, 0, 0⟩ cs).paid ≤ cap ∧
    (settle ⟨cap, subcap, 0, 0, 0⟩ cs).nestedPaid ≤ subcap := by
  have h := conservation ⟨cap, subcap, 0, 0, 0⟩ cs
  simp only [Nat.zero_add] at h
  omega

def fee (lo hi day amount : Nat) : Nat :=
  if lo ≤ day ∧ day < hi then amount else 0

def fees (lo hi : Nat) (xs : List (Nat × Nat)) : Nat :=
  (xs.map (fun x => fee lo hi x.1 x.2)).sum

theorem fee_start (lo hi a : Nat) (h : lo < hi) : fee lo hi lo a = a := by
  simp [fee, h]

theorem fee_end (lo hi a : Nat) : fee lo hi hi a = 0 := by
  simp [fee]

theorem adjacent_fees (lo mid hi : Nat) (xs : List (Nat × Nat))
    (h : lo ≤ mid) (g : mid ≤ hi) :
    fees lo mid xs + fees mid hi xs = fees lo hi xs := by
  induction xs with
  | nil => simp [fees]
  | cons x xs ih =>
    have single : fee lo mid x.1 x.2 + fee mid hi x.1 x.2 = fee lo hi x.1 x.2 := by
      unfold fee
      split <;> split <;> split <;> omega
    unfold fees at *
    simp only [List.map_cons, List.sum_cons]
    omega

def cutoff (renewal notice : Nat) : Option Nat :=
  if notice ≤ renewal then some (renewal - notice) else none

theorem notice_boundary (renewal notice day : Nat) :
    cutoff renewal notice = some day ↔ day + notice = renewal := by
  unfold cutoff
  split <;> simp <;> omega

end ContractReview.Exposure
