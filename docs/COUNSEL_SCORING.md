# Counsel scoring v2

Run `contract-intel score-benchmark /private/scores.json` on adjudicated records from the [evaluation protocol](build/08-evaluation.md). Keep input, outputs and reviewer materials private. This offline command calculates the scoring gate only. It leaves legacy evaluations unchanged. Exit 0 means the supplied full comparison meets the numerical and declared checks, 1 means blocked or pilot and 2 means input or tool error.

## Preparing the record

Use the following exact top-level fields.

- `version` is integer 2. Set `mode` to `pilot` for E01, E07, E13, E19, E20, E25, E29, E33, E36 and E40 or `full` for E01 through E40.
- `matched` is a boolean attesting that the environments and inputs were matched under the protocol. `technical_pass` is a boolean attesting that every hard technical gate passed. Set either to false if uncertain.
- `cases` is an object keyed by every planned ID, including missing runs. Each value has `input_sha256` (distinct lowercase SHA-256 of the frozen input including role) and `na` (map of excluded rubric dimensions to nonblank predeclared reasons, or an empty object). Keep the identical exclusions for all arms and repeats. Freeze the manifest independently before review.
- `runs` is an array of adjudicated attempts. Use A for reference, B for baseline and C for candidate. Each has repeats 1, 2 and 3. Give each attempt a unique private evidence reference. For a timed-out or invalid attempt use status `timeout` or `invalid` and omit scores. Never select the best of several attempts.

Synthetic fragment of one scored row with no exclusions:

```json
{
  "case": "E01", "arm": "C", "repeat": 1, "status": "scored",
  "input_sha256": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
  "evidence_id": "synthetic-C-01-1", "critical": false,
  "scores": {
    "correctness": 1, "issues": 2, "drafting": 2, "commercial": 2,
    "negotiation": 2, "role": 2, "evidence": 2, "communication": 2
  }
}
```

In this order the weights are 20, 15, 15, 15, 10, 10, 10 and 5. Each applicable score must be integer 0, 1 or 2. Omitted required work gets 0. Excluded keys must be absent. The weighted sum divided by twice the applicable weight, multiplied by 100, gives 90% for this row. The Python helper `score_dimensions(scores, na)` computes that percentage.

## Interpretation

Missing and failed attempts count as zero in descriptive means and disable the paired comparison. Malformed scores and duplicates invalidate the input. Average three attempts within each case, then average cases equally. The full gate requires candidate mean at least 90, zero critical candidate failures, complete matched evidence, declared technical checks, nonnegative candidate minus reference mean, and no negative lower bound. Inspect baseline regressions independently.

The paired interval uses a percentile cluster bootstrap with 2,000 resamples, seed 2401 and nearest ranks 50 and 1,950. Resample whole case clusters with replacement, keeping E19/E20, E21/E22 and E23/E24 together when present. Each draw averages over the sampled cases, including both members of a sampled twin. Gate arithmetic uses exact fractions before display conversion. This descriptive interval cannot establish equivalence beyond the supplied cases.

The scorer cannot authenticate evidence, environment equality, declared hashes or reviewer independence. Check those separately. It neither calls a model nor authorises publication. For a self-contained synthetic test run `python -m unittest discover -s tests -p test_counsel_scoring.py`. The fixture builder there shows complete input shapes for both modes.
