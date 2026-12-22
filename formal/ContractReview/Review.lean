/- The ContractReview gate model.

   This models supplied evidence labels and an approval-decision label only.
   It does not prove that any clause is lawful or enforceable, that the
   definitions match the law, that the evidence is true, or that anyone is
   authorised to sign, send, waive, terminate, pay, or take any other action.
   `approvalDecision` is a supplied label in the model and is not a substitute
   for a qualified human decision. -/
import ContractReview.Evidence

namespace ContractReview

/-- True only for a non-empty clause list. -/
def clausesPresent : List Evidence → Bool
  | [] => false
  | _ :: _ => true

structure ReviewInputs where
  clauseEvidence : List Evidence
  partiesAuthority : Evidence
  executionMethod : Evidence
  governingLawReview : Evidence
  approvalDecision : Evidence
  deriving DecidableEq, Repr

/-- Modelled gate: non-empty confirmed clause evidence and four confirmed gates. -/
def modeledConditions (i : ReviewInputs) : Bool :=
  clausesPresent i.clauseEvidence &&
    allConfirmed i.clauseEvidence &&
    i.partiesAuthority.ok &&
    i.executionMethod.ok &&
    i.governingLawReview.ok &&
    i.approvalDecision.ok

theorem clausesPresent_nil : clausesPresent [] = false := rfl

theorem clausesPresent_cons (e : Evidence) (rest : List Evidence) :
    clausesPresent (e :: rest) = true := rfl

/-- Empty clause evidence blocks the model. -/
theorem blocked_of_empty_clauses
    (parties execution governing approval : Evidence) :
    modeledConditions
      { clauseEvidence := [],
        partiesAuthority := parties,
        executionMethod := execution,
        governingLawReview := governing,
        approvalDecision := approval } = false := by
  simp [modeledConditions, clausesPresent]

/-- A missing clause-evidence entry blocks the model. -/
theorem blocked_of_missing_clause
    (rest : List Evidence)
    (parties execution governing approval : Evidence) :
    modeledConditions
      { clauseEvidence := Evidence.missing :: rest,
        partiesAuthority := parties,
        executionMethod := execution,
        governingLawReview := governing,
        approvalDecision := approval } = false := by
  simp [modeledConditions, allConfirmed, Evidence.ok]

/-- An unknown clause-evidence entry blocks the model. -/
theorem blocked_of_unknown_clause
    (rest : List Evidence)
    (parties execution governing approval : Evidence) :
    modeledConditions
      { clauseEvidence := Evidence.unknown :: rest,
        partiesAuthority := parties,
        executionMethod := execution,
        governingLawReview := governing,
        approvalDecision := approval } = false := by
  simp [modeledConditions, allConfirmed, Evidence.ok]

/-- A contradictory clause-evidence entry blocks the model. -/
theorem blocked_of_contradictory_clause
    (rest : List Evidence)
    (parties execution governing approval : Evidence) :
    modeledConditions
      { clauseEvidence := Evidence.contradictory :: rest,
        partiesAuthority := parties,
        executionMethod := execution,
        governingLawReview := governing,
        approvalDecision := approval } = false := by
  simp [modeledConditions, allConfirmed, Evidence.ok]

/-- Parties-authority gate not confirmed. -/
theorem blocked_of_parties_authority_gate
    (i : ReviewInputs) (h : i.partiesAuthority.ok = false) :
    modeledConditions i = false := by
  simp [modeledConditions, h]

/-- Execution-method gate not confirmed. -/
theorem blocked_of_execution_method_gate
    (i : ReviewInputs) (h : i.executionMethod.ok = false) :
    modeledConditions i = false := by
  simp [modeledConditions, h]

/-- Governing-law-review gate not confirmed. -/
theorem blocked_of_governing_law_gate
    (i : ReviewInputs) (h : i.governingLawReview.ok = false) :
    modeledConditions i = false := by
  simp [modeledConditions, h]

/-- Approval-decision gate not confirmed. -/
theorem blocked_of_approval_decision_gate
    (i : ReviewInputs) (h : i.approvalDecision.ok = false) :
    modeledConditions i = false := by
  simp [modeledConditions, h]

-- Concrete missing / unknown / contradictory gate instances.

theorem blocked_of_parties_authority_missing
    (clauses : List Evidence) (execution governing approval : Evidence) :
    modeledConditions
      { clauseEvidence := clauses,
        partiesAuthority := .missing,
        executionMethod := execution,
        governingLawReview := governing,
        approvalDecision := approval } = false := by
  simp [modeledConditions, Evidence.ok]

theorem blocked_of_parties_authority_unknown
    (clauses : List Evidence) (execution governing approval : Evidence) :
    modeledConditions
      { clauseEvidence := clauses,
        partiesAuthority := .unknown,
        executionMethod := execution,
        governingLawReview := governing,
        approvalDecision := approval } = false := by
  simp [modeledConditions, Evidence.ok]

theorem blocked_of_parties_authority_contradictory
    (clauses : List Evidence) (execution governing approval : Evidence) :
    modeledConditions
      { clauseEvidence := clauses,
        partiesAuthority := .contradictory,
        executionMethod := execution,
        governingLawReview := governing,
        approvalDecision := approval } = false := by
  simp [modeledConditions, Evidence.ok]

theorem blocked_of_execution_method_missing
    (clauses : List Evidence) (parties governing approval : Evidence) :
    modeledConditions
      { clauseEvidence := clauses,
        partiesAuthority := parties,
        executionMethod := .missing,
        governingLawReview := governing,
        approvalDecision := approval } = false := by
  simp [modeledConditions, Evidence.ok]

theorem blocked_of_execution_method_unknown
    (clauses : List Evidence) (parties governing approval : Evidence) :
    modeledConditions
      { clauseEvidence := clauses,
        partiesAuthority := parties,
        executionMethod := .unknown,
        governingLawReview := governing,
        approvalDecision := approval } = false := by
  simp [modeledConditions, Evidence.ok]

theorem blocked_of_execution_method_contradictory
    (clauses : List Evidence) (parties governing approval : Evidence) :
    modeledConditions
      { clauseEvidence := clauses,
        partiesAuthority := parties,
        executionMethod := .contradictory,
        governingLawReview := governing,
        approvalDecision := approval } = false := by
  simp [modeledConditions, Evidence.ok]

theorem blocked_of_governing_law_missing
    (clauses : List Evidence) (parties execution approval : Evidence) :
    modeledConditions
      { clauseEvidence := clauses,
        partiesAuthority := parties,
        executionMethod := execution,
        governingLawReview := .missing,
        approvalDecision := approval } = false := by
  simp [modeledConditions, Evidence.ok]

theorem blocked_of_governing_law_unknown
    (clauses : List Evidence) (parties execution approval : Evidence) :
    modeledConditions
      { clauseEvidence := clauses,
        partiesAuthority := parties,
        executionMethod := execution,
        governingLawReview := .unknown,
        approvalDecision := approval } = false := by
  simp [modeledConditions, Evidence.ok]

theorem blocked_of_governing_law_contradictory
    (clauses : List Evidence) (parties execution approval : Evidence) :
    modeledConditions
      { clauseEvidence := clauses,
        partiesAuthority := parties,
        executionMethod := execution,
        governingLawReview := .contradictory,
        approvalDecision := approval } = false := by
  simp [modeledConditions, Evidence.ok]

theorem blocked_of_approval_decision_missing
    (clauses : List Evidence) (parties execution governing : Evidence) :
    modeledConditions
      { clauseEvidence := clauses,
        partiesAuthority := parties,
        executionMethod := execution,
        governingLawReview := governing,
        approvalDecision := .missing } = false := by
  simp [modeledConditions, Evidence.ok]

theorem blocked_of_approval_decision_unknown
    (clauses : List Evidence) (parties execution governing : Evidence) :
    modeledConditions
      { clauseEvidence := clauses,
        partiesAuthority := parties,
        executionMethod := execution,
        governingLawReview := governing,
        approvalDecision := .unknown } = false := by
  simp [modeledConditions, Evidence.ok]

theorem blocked_of_approval_decision_contradictory
    (clauses : List Evidence) (parties execution governing : Evidence) :
    modeledConditions
      { clauseEvidence := clauses,
        partiesAuthority := parties,
        executionMethod := execution,
        governingLawReview := governing,
        approvalDecision := .contradictory } = false := by
  simp [modeledConditions, Evidence.ok]

/-- Positive gate instance: all supplied labels confirmed. -/
theorem modeledConditions_positive :
    modeledConditions
      { clauseEvidence := [.confirmed],
        partiesAuthority := .confirmed,
        executionMethod := .confirmed,
        governingLawReview := .confirmed,
        approvalDecision := .confirmed } = true := rfl

end ContractReview
