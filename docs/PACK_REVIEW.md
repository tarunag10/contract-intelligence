# Cross-document drafting review

Run a structural review of one fictional transaction assembled from the [drafting studio](DRAFTING_STUDIO.md). The engine renders source forms locally. It does not read uploaded agreements or authenticate versions, signatures, authority, governing law or the parties' actual order of precedence.

## Start with the examples

```sh
contract-intel pack tests/fixtures/studio_pack/complete.json
contract-intel pack tests/fixtures/studio_pack/conflicts.json
```

For a fresh editable example use the Python API:

```python
from contract_intelligence.pack_review import review

request = review({"action": "example"})
first = review(request)
assert first["complete"]
request["documents"][1]["answers"]["price"] = 180000
second = review(request)
assert not second["complete"] and "text" not in second
```

The initial pack contains the master services agreement, statement of work, processing instructions, security schedule and exit plan. In this fictional example the parties intend the price and scope in the order to repeat the entire master commitment. A different price calls for a decision about addition, allocation or replacement. Do not silently prefer the higher-ranked value. The negative fixture also changes IP ownership and omits the security schedule.

## Input and review rules

Supply exactly three fields. The action is `review`. The `precedence` array lists all expected form IDs once each, highest first. The `documents` array contains objects with form_id, answers and optional variants in the same format as studio rendering. Omit the individual action keys. Every schedule's parent answer must be the literal ID of the first agreement. Valid roots are COM-01, TEC-01 and TEC-02. One form per ID is supported. Separate orders with distinct economics require separate reviews.

- Missing expected instruments and unranked additions block consolidation. For these exercises TEC-01 requires TEC-07 and TEC-08. DAT-01 and DAT-07 each require DAT-10. These are synthetic transaction assumptions, not legal requirements. The supplied inventory may still omit real-world documents.
- A second standalone agreement or a free-text LIF-01 variation requires manual reconciliation. Neither rank nor date resolves a legal conflict automatically.
- Match common party labels, effective dates, end dates, price, scope, product, hours, data, region, law, forum, format and transfer destination where shared. Values are compared exactly after trimming outer spaces. A delivery outside the parent term blocks. A distinct workstream, staggered start or permitted exception must be resolved outside this single-transaction pilot.
- Repeated clause families with identical variants generate review notes. Differing variants block. The dependency graph identifies source and target paragraph locators. An absent advisory link is a prompt to check applicability. Only specified required schedules are mandatory for inventory checks.
- The independent cross-family checks flag supplier backup retention alongside processor deletion, a broad continuity undertaking alongside unpaid-balance suspension and completion-only billing alongside monthly credits. A total fee by itself does not establish a monthly allocation. Verify the fee basis before relying on the credit.
- A finding includes an action for the reviewer and references with form ID, paragraph number, exact excerpt and the digest of the rendered source. Excerpts are capped at the first 500 characters. Missing documents have no invented quotation. Inspect the entire source for longer text.

## Interpreting the report

The coverage array accounts for numbered paragraphs plus missing instruments. Checked means included in these deterministic tests. It cannot demonstrate that a lawyer reviewed every obligation. The manifest identifies each generated form by SHA-256 and records the proposed hierarchy. The snapshot digest covers this manifest. Preserve the original request privately for reproduction.

Only a structurally complete pack includes `text` and its UTF-8 `sha256`. This is a bundle of unchanged drafts in the proposed order, retaining each title and local numbering. No wording is silently merged or deleted. Keep the remainder of the report internal. Missing inputs, inconsistent positions or scope conflicts require correction of the source requests and a fresh review. No approval flag bypasses the checks. Every result requires human review.

Run `python -m unittest discover -s tests -p test_pack_review.py` for offline positive, negative, mutation and traceability tests.
