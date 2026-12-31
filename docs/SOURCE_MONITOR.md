# Offline source monitor

Use `source-monitor` to compare a batch of local [source review records](SOURCE_REVIEW.md) with previously frozen source and review digests. It performs one offline check. It never retrieves pages, schedules further checks, promotes a new baseline or edits legal guidance. The existing `source-watch` command remains separate.

## Try the synthetic exercise

Save `{"action":"example"}` in a private folder as example.json, then run:

```sh
contract-intel source-monitor example.json > batch.json
contract-intel source-monitor batch.json
```

The fictional batch includes two registered jurisdictions with invented passages and dates. Neither passage is from the referenced legislation. The second command should return unchanged and exit 0. In a copy, advance the batch as_of to 2028-01-01. Both reviews are stale and the stated evidence windows have expired, so the output is blocked and the command exits 1. Remove one records entry to see a missing-record alert. Malformed batch envelopes cause input error 2.

## Preparing a real batch

1. Independently maintain a list of expected jurisdiction IDs. Set action to watch and as_of to the ISO date on which evidence should be reassessed. Supply expected as a nonempty list with no repeats. A module removed from all three inputs cannot be detected. Protect the expected inventory independently.
2. Supply pins as an object keyed by expected ID. Each value contains exactly source_sha256 and fingerprint from a previously reviewed source record. Keep this baseline in independently controlled storage. Never derive the replacement pins from an unreviewed batch result.
3. Supply records keyed by the same IDs. Each value is a complete source-review request with action review. Keep its original as_of. The evaluator checks validity at the batch date, so replaying an older record cannot hide staleness. A later record date triggers a future-record alert.
4. For a replacement, include the prior source object as previous, its source_sha256 as source.supersedes_sha256, an independent version and new review evidence. The old pin remains unchanged during comparison. A valid successor still raises source_changed. A mismatched predecessor blocks classification. Verify the official text, status, effective date and transitional treatment separately.
5. Inspect every row. Event describes source text movement only when a predecessor is linked or the source digest matches. An unchanged text event can accompany a metadata change, withdrawal or stale review. Inspect status and blockers even if event is unchanged. Broken review evidence, invalid source records and missing pins cannot produce a quiet result.
6. Row impact contains the registry's candidate clauses and studio forms. Batch impact deduplicates candidates from rows with alerts only. Empty links provide no proof of unaffected instruments. Investigate downstream references privately and preserve earlier snapshots. Only a qualified independent review should inform a separate baseline update.

All fingerprints are consistency checks on supplied material. They do not establish source authenticity, reviewer identity, legal currency or approval. Run `python -m unittest discover -s tests -p test_source_monitor.py` for the offline controls.
