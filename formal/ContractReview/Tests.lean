/- Compile-time examples for the ContractReview model.

   These check the stated model only. They do not check any real clause,
   contract, approval, date, or legal conclusion. -/
import ContractReview.Evidence
import ContractReview.Review
import ContractReview.Deadlines

namespace ContractReview

-- Positive case: all supplied labels confirmed and one clause item.
example :
    modeledConditions
      { clauseEvidence := [.confirmed],
        partiesAuthority := .confirmed,
        executionMethod := .confirmed,
        governingLawReview := .confirmed,
        approvalDecision := .confirmed } = true := by
  decide

-- Two confirmed clauses.
example :
    modeledConditions
      { clauseEvidence := [.confirmed, .confirmed],
        partiesAuthority := .confirmed,
        executionMethod := .confirmed,
        governingLawReview := .confirmed,
        approvalDecision := .confirmed } = true := by
  decide

-- Blocking states for clause evidence.
example :
    modeledConditions
      { clauseEvidence := [],
        partiesAuthority := .confirmed,
        executionMethod := .confirmed,
        governingLawReview := .confirmed,
        approvalDecision := .confirmed } = false := by
  decide

example :
    modeledConditions
      { clauseEvidence := [.missing],
        partiesAuthority := .confirmed,
        executionMethod := .confirmed,
        governingLawReview := .confirmed,
        approvalDecision := .confirmed } = false := by
  decide

example :
    modeledConditions
      { clauseEvidence := [.unknown],
        partiesAuthority := .confirmed,
        executionMethod := .confirmed,
        governingLawReview := .confirmed,
        approvalDecision := .confirmed } = false := by
  decide

example :
    modeledConditions
      { clauseEvidence := [.contradictory],
        partiesAuthority := .confirmed,
        executionMethod := .confirmed,
        governingLawReview := .confirmed,
        approvalDecision := .confirmed } = false := by
  decide

-- Blocking state for a mixed list: one confirmed item is not enough.
example :
    modeledConditions
      { clauseEvidence := [.confirmed, .missing],
        partiesAuthority := .confirmed,
        executionMethod := .confirmed,
        governingLawReview := .confirmed,
        approvalDecision := .confirmed } = false := by
  decide

-- Blocking state for each gate.
example :
    modeledConditions
      { clauseEvidence := [.confirmed],
        partiesAuthority := .missing,
        executionMethod := .confirmed,
        governingLawReview := .confirmed,
        approvalDecision := .confirmed } = false := by
  decide

example :
    modeledConditions
      { clauseEvidence := [.confirmed],
        partiesAuthority := .confirmed,
        executionMethod := .unknown,
        governingLawReview := .confirmed,
        approvalDecision := .confirmed } = false := by
  decide

example :
    modeledConditions
      { clauseEvidence := [.confirmed],
        partiesAuthority := .confirmed,
        executionMethod := .confirmed,
        governingLawReview := .contradictory,
        approvalDecision := .confirmed } = false := by
  decide

example :
    modeledConditions
      { clauseEvidence := [.confirmed],
        partiesAuthority := .confirmed,
        executionMethod := .confirmed,
        governingLawReview := .confirmed,
        approvalDecision := .missing } = false := by
  decide

-- Calendar arithmetic examples (abstract natural days only).
example : dayAfter 10 0 = 10 := by decide
example : dayAfter 10 5 = 15 := by decide
example : 10 ≤ dayAfter 10 5 := by decide
example : dayAfter (10 + 3) 5 = dayAfter 10 5 + 3 := by decide

end ContractReview
