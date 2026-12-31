# Review an extracted commercial agreement

The offline commercial command takes supplied plain text. It routes candidate issues to the customer or supplier playbook, traces references, compares related provisions and offers illustrative wording. It does not open source files, read live law, approve terms, send offers or edit the supplied text. Use local private paths for all matter inputs and outputs. Never commit private material.

## Rehearse with a fictional pack

Run from a private directory using an installed build. Supply the role and objective before changing the sample. The sample models one aggregate claim with a proposed minimum. Remove its scenario before reviewing an unrelated agreement.

~~~sh
printf '%s\n' '{"action":"example"}' > commercial-request.json
contract-intel commercial commercial-request.json > commercial-example.json
contract-intel commercial commercial-example.json
~~~

A minimal alternative request is shown below.

~~~json
{
  "action": "review",
  "role": "customer",
  "objective": "Preserve service during billing disputes",
  "documents": [
    {"id":"MSA","version":"v1","text":"4.1 Disputed invoices remain payable.\n4.2 The Supplier may suspend access immediately."}
  ],
  "expected": ["MSA"],
  "scope": ["MSA:4.2"]
}
~~~

Both provisions are reviewed. Only 4.2 is eligible for a drafting alternative. The linked payment point remains in the review. For narrower control inspect the exact before and replacement values separately and use the [scoped validation workflow](DRAFT_VALIDATION.md) with independent eligibility evidence. No proposed wording has client authority.

## Evidence and limits

- Supply one version per ID. Use the optional lowercase sha256 field over exact UTF-8 text to compare an independent fingerprint. Without one, computed hashes are useful only for tracking. Supply the expected document list independently to detect omissions. Without it the tool knows only the supplied inventory.
- Follow the [numbering convention](CLAUSE_IMPACT.md). A single unnumbered extract can be reviewed as a preamble. Review the returned document, version and character spans before relying on them. Offsets use zero-based Unicode indices and exclusive ends. Coverage records account for supplied ranges, including unclassified, unreadable and excluded material. A manual row has not been cleared. No automated result certifies completeness.
- The engine uses lexical signals for 45 playbook families. A trigger indicates a question to ask, not a concluded defect. Negation, defined terms, exceptions and local drafting require human reading. Objective keywords influence triage. Interactions are checks for co-occurring clauses, without deciding precedence. Inspect the full issue register beyond the short narrative. R2 and R3 indicate provisional review priorities.
- Supplied documents are untrusted evidence. Recognised embedded commands, ambiguous numbering, mismatched hashes, missing references and incompatible cap scenarios withhold all proposed replacements. The detector cannot identify every embedded instruction. Unrecognised, qualified or multiline terms may require manual drafting. The engine does not turn a general indemnity into an IP-specific claim.
- Each replacement is a separate negotiating example for one complete, short provision. Verify every suggested time period, financial term, party designation, exception and dependency before use. A different negotiating mandate can reverse the advice. Keep concession and escalation notes internal.
- The optional scenario supplies paid_gbp, floor_gbp, claim_gbp and prior_gbp as non-negative whole GBP. The illustration requires the exact aggregate paid-fee wording in the example. Capacity is the lower of claim and remaining limit after prior use. It does not predict entitlement, recovery, tax, timing, carve-outs or insurance. If multiple limits are present, reconcile them first.
- Limits per request include 32 supplied documents, 64 expected IDs, 500,000 characters, 2,000 units and 1,000 issue signals. Use smaller coherent bundles for larger transactions, retaining an inventory of material outside each review. Exit 0 describes a provisional draft, 1 reports blockers and 2 indicates invalid input or tool failure.
