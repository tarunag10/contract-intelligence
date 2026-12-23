# Offline source review and change control

This tool checks the internal consistency of supplied research records against the jurisdiction catalogue. It never fetches a page, certifies a source, authenticates a reviewer or updates a contract. A matching digest is a reproducibility check. Anyone who can edit an input can also compute a new digest.

## Fictional walkthrough

Save `{"action":"example"}` as a JSON request in a private folder. Run the installed CLI:

```sh
contract-intel source-review example.json > exercise.json
contract-intel source-review exercise.json
```

The exercise uses the England and Wales registry URL and pinpoint to test matching. Its invented passage, dates and reviewer names have no connection to the actual provision. The example starts with a simulated matching fingerprint. The output status `recorded_for_review` means only that the supplied record met the structural checks. Current-law verification, legal approval and external authorisation remain false. Do not use the demonstration as evidence.

## Review procedure

1. Obtain the official source independently. Record the exact registered URL, including any query and fragment, and pinpoint. Check version, territory, language, commencement, transitional rules, relevant exceptions and subsequent developments. Keep law separate from guidance, contractual terms and policy. Store only a permitted passage in the private review file.
2. Set action to `review`, id to the jurisdiction module ID and as_of to the evaluation date. Supply source, previous and review objects using the exercise shape. Use null for previous and source.supersedes_sha256 for the first record. Supply all fields, including an explicit list of conflicts. Do not omit unresolved conflicting sources.
3. The source object carries url, pinpoint, version, extract, quote, proposition, observed_on, effective_from, expires_on, status, conflicts and supersedes_sha256. Use at most 200,000 characters for the extract and 500 for the exact quote. The quote must occur exactly once, including punctuation and whitespace. The zero-based quote_offset counts Unicode characters. Matching text alone does not establish that the excerpt belongs to the page or supports the proposition.
4. The review object carries author, reviewer, reviewed_on, review_by, decision and fingerprint. A distinct reviewer should verify the source and proposition independently. The tool compares labels after Unicode compatibility normalisation, whitespace folding and case folding. Keep actual identity, qualifications, conflicts, signed review evidence and the original capture in controlled storage.
5. Use pending, rejected or recorded for decision. To prepare an independently reviewed record, supply the intended final decision and all metadata, leave fingerprint empty and inspect the candidate digest and blockers. A qualified reviewer should verify those exact inputs separately before recording the digest. Do not automatically copy candidate fingerprints into review files. The digest covers module metadata, current and predecessor source hashes, impact mapping, author, reviewer, decision and review dates. It excludes its own value and the query date so later queries recheck currency without rewriting the record.

## Dates and status

Use YYYY-MM-DD. The effective date is inclusive and expiry is exclusive. The observation must precede or coincide with review, which must occur no later than the query. The review_by date is the last allowed assessment day. These are conservative evidence checks for this workflow. A record collected later does not establish what was available on a historical date. For an unknown or open-ended expiry use null and leave the result blocked for manual review. Never invent a sunset date or substitute a review deadline for a statutory date.

The supported source states are active, withdrawn, superseded, unavailable and unknown. Only active can pass structural checks. Missing evidence, stale review, unresolved conflict, reused version, mismatched locator, non-legislative registry entry or changed fingerprint prevents a clear structural result. The non-legislative gate restricts the pilot's scope and does not determine the authority of a judgment. Unknown fields, malformed types and invalid dates are input errors.

## Replacing an observed version

Keep the prior record unchanged. In a new request, place the prior source object in previous and its reported source_sha256 in source.supersedes_sha256. Record a distinct version label, observation date and any substantive differences. Check the review again. The source hash is over canonical UTF-8 JSON of the array containing the domain label source-v1, the module ID and the full source object. The separate extract_sha256 covers just the supplied extract. The predecessor check spans one link. Keep the full chain privately.

The change event compares extracts and distinguishes initial observation, unavailable text, identical text, whitespace-only edits and potential substantive changes. Inspect changed_fields even when wording is unchanged. A withdrawal or revised effective date can matter independently. Candidate clause and form IDs in impact identify where to investigate. No downstream document is changed, and an empty list does not prove there is no impact.

Run `python -m unittest discover -s tests -p test_source_review.py` for the offline controls.
