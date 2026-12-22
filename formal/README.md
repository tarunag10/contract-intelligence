# Formal verification layer

LEAN in `core/` is an operating mnemonic. Lean 4 is a separate theorem prover. This directory is isolated from the Python package and is not legal approval.

## ContractReview Lake project

`formal/` contains a standalone Lake project pinned to `leanprover/lean4:v4.19.0`:

- `ContractReview/Evidence.lean` — enumerated evidence states (`confirmed`, `missing`, `unknown`, `contradictory`), `Evidence.ok`, `Evidence.parse`, `allConfirmed`, and the head/append lemmas.
- `ContractReview/Review.lean` — `ReviewInputs`, `modeledConditions`, and blocking theorems for empty, missing, unknown, or contradictory clause evidence, and for each non-confirmed gate.
- `ContractReview/Deadlines.lean` — abstract natural-day offset arithmetic (`dayAfter`, zero offset, never before trigger, shift invariance).
- `ContractReview/Tests.lean` — compile-time examples for the positive case, blocking states, and calendar arithmetic.
- `Main.lean` — executable `contractreview` with `check <file>` and `check-stdin`; accepts only enumerated statuses, limits clause evidence to 100 items, prints exactly `conditions_satisfied` or `blocked`, and exits 2 on invalid input.
- `Audit.lean` — prints axioms for every named theorem.

Comments in the Lean files state the model limits. The project models supplied evidence labels and approval-decision labels only. It does not prove enforceability, legality, authority, evidence truth, or permission to sign, send, waive, terminate, or pay. It contains no `sorry`, `admit`, `axiom`, or `native_decide`. Build with `lake build`, then run `lake env lean Audit.lean`. The Python bridge checks only the narrow model and its fixed executable boundary; see `formal-bridge/`.

**Status note:** Lean/lake were not installed in the build VM used for this change. The Lean files were written but not compiled there. Do not claim a Lean build or axiom-audit pass until CI or a local run produces the output.

## Earlier cap pilot

The earlier `Cap.lean` pilot remains a narrow research model: if an expressly applicable cap is modelled as `min(claim, cap)`, the result is not greater than that cap. It does not establish that a real cap applies, that the model captures all exceptions, or that a contract is enforceable. It used Lean 4.36.0 in an earlier environment; it is not part of the ContractReview Lake build. If Lean is not available, state **LEAN PROOF NOT RUN**.
