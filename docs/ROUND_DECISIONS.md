# M01 draft selection history

Use `resolve_decisions(changes, history, snapshot_sha256)` from `contract_intelligence.round_decisions` only after comparing the complete [M01 versions](build/04-matters.md). The caller must compute the current snapshot digest independently of the history, covering the entire matter and all three versions. A changed schedule invalidates earlier decisions even on unchanged MSA text. Never copy an old decision onto a new digest without renewed review.

Pass the complete `changes` array from the comparison and preserve all comparison blockers. The gate supports MSA:8.1 and SLA:2.2. It checks changed units, ignores descriptive state when deciding and cannot detect a caller omitting a unit. If comparison fails or no changed unit exists, do not use this gate to infer a consolidated draft.

## Example ordered history

This fictional digest is a placeholder. Use the actual reviewed snapshot for each record. Each row is private review metadata and must stay outside clean drafts.

```json
[
  {
    "id": "D1", "unit": "MSA:8.1", "action": "reject_counter", "version": "v3",
    "snapshot_sha256": "1111111111111111111111111111111111111111111111111111111111111111",
    "supersedes": null, "reviewer": "Reviewer-1", "reason": "The counter removes the implementation floor."
  },
  {
    "id": "D2", "unit": "SLA:2.2", "action": "needs_more_facts", "version": null,
    "snapshot_sha256": "1111111111111111111111111111111111111111111111111111111111111111",
    "supersedes": null, "reviewer": "Reviewer-1", "reason": "Check the interaction with termination rights."
  },
  {
    "id": "D3", "unit": "MSA:8.1", "action": "select_draft", "version": "v2",
    "snapshot_sha256": "1111111111111111111111111111111111111111111111111111111111111111",
    "supersedes": "D1", "reviewer": "Reviewer-1", "reason": "Keep the proposed floor in the working draft."
  },
  {
    "id": "D4", "unit": "SLA:2.2", "action": "select_draft", "version": "v1",
    "snapshot_sha256": "1111111111111111111111111111111111111111111111111111111111111111",
    "supersedes": "D2", "reviewer": "Reviewer-1", "reason": "Retain the original non-exclusive credit wording for discussion."
  }
]
```

With both changes present, rows D1–D2 block both units. D3 alone clears only the MSA question, so the returned selections remain empty. With D4 added and the matching snapshot, selections are `{"MSA:8.1":"v2","SLA:2.2":"v1"}`. Only `select_draft` positively chooses a line. It can choose v1, v2 or v3. Rejecting v3 does not reinstate v2 or v1. Reversing an earlier decision requires a new explicit decision referencing the current predecessor. Read the actual text even when two versions match.

## Validation boundaries

Supply a JSON list of at most 1,000 records with exactly the example fields. Use a unique ID of 1–80 ASCII letters, digits, dots, hyphens or underscores, a nonblank reviewer of at most 128 characters and a nonblank reason of at most 2,000 characters. Digests are 64 lowercase hexadecimal characters. The first decision per unit has null supersedes. Each later row must supersede the immediate prior ID for that unit. Forks, forward references, malformed rows and cross-unit references block the entire result. Earlier superseded records retain their historical digests. All active records must bind to the current snapshot.

An empty blocker list records draft choices only. The gate cannot authenticate identities, verify authority, prove a history was preserved, determine legal effect or authorise any external action. Retain the source history separately in controlled storage. Recheck the snapshot and final text delta before export.

Run `python -m unittest discover -s tests -p test_round_decisions.py` to exercise the gate offline.
