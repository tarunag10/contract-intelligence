/- Axiom audit for every named theorem in the ContractReview model.

   Run with:
     lake env lean Audit.lean > contract-axioms.txt

   The CI workflow rejects forbidden commands in Lean sources and checks that
   only propext, Classical.choice, and Quot.sound appear. -/
import ContractReview
import ContractReview.Tests

#print axioms ContractReview.allConfirmed_head
#print axioms ContractReview.allConfirmed_append
#print axioms ContractReview.clausesPresent_nil
#print axioms ContractReview.clausesPresent_cons
#print axioms ContractReview.blocked_of_empty_clauses
#print axioms ContractReview.blocked_of_missing_clause
#print axioms ContractReview.blocked_of_unknown_clause
#print axioms ContractReview.blocked_of_contradictory_clause
#print axioms ContractReview.blocked_of_parties_authority_gate
#print axioms ContractReview.blocked_of_execution_method_gate
#print axioms ContractReview.blocked_of_governing_law_gate
#print axioms ContractReview.blocked_of_approval_decision_gate
#print axioms ContractReview.blocked_of_parties_authority_missing
#print axioms ContractReview.blocked_of_parties_authority_unknown
#print axioms ContractReview.blocked_of_parties_authority_contradictory
#print axioms ContractReview.blocked_of_execution_method_missing
#print axioms ContractReview.blocked_of_execution_method_unknown
#print axioms ContractReview.blocked_of_execution_method_contradictory
#print axioms ContractReview.blocked_of_governing_law_missing
#print axioms ContractReview.blocked_of_governing_law_unknown
#print axioms ContractReview.blocked_of_governing_law_contradictory
#print axioms ContractReview.blocked_of_approval_decision_missing
#print axioms ContractReview.blocked_of_approval_decision_unknown
#print axioms ContractReview.blocked_of_approval_decision_contradictory
#print axioms ContractReview.modeledConditions_positive
#print axioms ContractReview.dayAfter_zero
#print axioms ContractReview.not_before_trigger
#print axioms ContractReview.dayAfter_shift
#print axioms ContractReview.Exposure.payment_bounds
#print axioms ContractReview.Exposure.nested_bound
#print axioms ContractReview.Exposure.excluded_preserves
#print axioms ContractReview.Exposure.ordinary_preserves_subcap
#print axioms ContractReview.Exposure.conservation
#print axioms ContractReview.Exposure.aggregate_bounds
#print axioms ContractReview.Exposure.fee_start
#print axioms ContractReview.Exposure.fee_end
#print axioms ContractReview.Exposure.adjacent_fees
#print axioms ContractReview.Exposure.notice_boundary
