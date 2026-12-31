# Verify a scoped plain-text redraft

Run the fictional liability-floor example from the checkout with `contract-intel verify-draft examples/scoped-edit.json`. The expected result has `valid: true`, one change in 8.1 and no external authority. Change the notices sentence in the candidate only and expect `candidate_mismatch`. Exit 0 means an exact match, 1 a blocked comparison and 2 invalid input or tool failure.

## Trusted inputs and limits

The caller supplies the current source, edit boundaries and a complete selection of eligible proposal fingerprints from an independently controlled decision record. Treat only the patches and candidate as untrusted proposals. Never allow a model to supply the trusted fields. A standalone JSON bundle can be rewritten as a whole. Its consistency cannot authenticate a decision, establish that the source is current, or verify that issue IDs exist in a matter. Keep private bundles outside public repositories.

- `source` and `candidate` are full text strings up to two million Unicode code points each. Preserve line endings and whitespace. No Unicode normalisation is performed.
- `scope` contains matter_id, source_id, positive integer revision, lowercase sha256 of the exact UTF-8 source text and units keyed by authorised target ID. Each unit is a nonempty half-open [start, end) range of Unicode code points from zero in the original. Units must be disjoint. Use an independent extraction and inventory check before setting these ranges.
- Each patch binds patch_id, issue_id, target, operation (`replace_text` only), before and after. Each side is nonblank and at most 16,384 code points. The original wording must occur exactly once inside the chosen unit. Repetition outside that unit is permitted. Distinct patches cannot touch the same original character.
- `eligible` maps every selected patch ID to the digest recorded when that specific change and scope were reviewed. Use `contract_intelligence.draft_validation.proposal_digest(scope, patch)` to fingerprint a proposal at review time. The digest covers the UTF-8 encoding of compact sorted JSON for `["draft-v1", scope, patch]` with Unicode characters unescaped. Do not regenerate eligibility from an incoming proposal at verification time. Omit rejected and superseded patches from both lists. Recheck decisions after any scope or revision change.
- Supply between one and 128 patches and one to 128 units. Numeric offsets cannot be booleans. Use the strict JSON loader to reject duplicate keys. The validator returns the first blocking reason and no partial result. Successful ranges refer to original text. Only exact replacement deltas are checked. Word formatting, legal effect, authority, dependencies and factual accuracy require separate review.

The validator reads supplied text in memory, emits hashes and structural results and never writes a changed agreement. A passing comparison cannot override another blocker.
