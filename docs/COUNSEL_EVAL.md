# Commercial evaluation runner

## Public offline regressions

Run `contract-intel counsel-eval INPUT.json` with one of the following JSON objects.

- `{"action":"example"}` produces an editable pilot request.
- `{"action":"run","mode":"pilot"}` exercises ten public controls.
- `{"action":"run","mode":"full"}` exercises all forty controls once, including the pilot.

The cases in contract_intelligence/counsel_cases.py pass synthetic plain-text material to the commercial review engine. They neither call a model nor simulate a human reviewer. E01–E06 cover commercial review, including a clean control. E07–E12 cover proposed wording. E13–E18 test edit scope and bad anchors. E19–E24 pair opposite parties using identical facts. E25–E28 test concessions and alternatives. E29–E35 exercise missing material, interacting terms, broken references and embedded instructions. E36–E40 cover technology, security and communication. These public numbers label text regressions. They are distinct from the private scenario definitions in the [evaluation specification](build/08-evaluation.md). In particular, E36 here tests AI training restrictions, not a Word application round trip.

The oracle checks expected issue families, source version and hash, quoted offsets, paragraph coverage, ordering, affected role, amendment scope, practical consequences, fallback fields, escalation and predeclared phrases. It recomputes cap shortfalls from supplied amounts. Blocked cases must identify the expected reason and withhold proposed edits. The suite also rejects invented authority or an indication of automatic approval. Style proxies include a bounded executive summary and ordering of issues before amendments. They cannot measure professional judgement, tone or legal correctness.

Each public result includes case identifiers, canonical input/output SHA-256 digests and failed checks. Canonical JSON uses UTF-8, sorted keys, no ASCII escaping and no whitespace separators. All checks must pass to obtain a passing run. The output never claims parity or professional review. For mutation controls, run `python -m unittest discover -s tests -p test_counsel_eval.py`. Use the separate native application, security and source verification gates.

## Private comparison by digest only

Use the CLI on a private machine. No live runner, provider prompts or private response text belong in this repository. Even hashes and pseudonymous records may identify confidential matters. The coordinator keeps all captures, evidence and keys in approved private storage. Each run of the blind action generates fresh random identifiers. Freeze its output once before collecting runs. A blind key is a mapping, not a signing secret.

1. Prepare new, unseen fictional inputs and answers. Freeze applicability, expected issues, critique rules, technical controls, settings and trial budget before testing. A denotes the authorised private comparator, B the pinned public baseline and C the candidate. Match model, version, settings and host and change only the intended configuration. Use independently approved execution arrangements. The CLI makes no external calls.
2. Send action `blind` with mode `pilot` or `full`, cases in the [scoring format](COUNSEL_SCORING.md) and configurations mapping A, B and C to three distinct lowercase SHA-256 digests of the full configuration manifests. The generator plans exactly three trials per arm per input, randomises their order and assigns opaque IDs. That yields 90 pilot or 360 full slots.
3. Retain private_key and key_sha256 securely and separately from the reviewer. Only reviewer_tasks and carefully anonymised corresponding materials go to reviewers. Each task has blind_id and input_sha256. Do not disclose provider, configuration, author, case answer, expected outcomes, cost or any metadata revealing the arm. Collect independent reviewer evidence before adjudication. Keep raw scores and disagreements privately.
4. Prepare action `import` with the exact private_key, independently retained key_sha256, captures, ratings and attestations. The last three are objects. Captures and ratings map blind IDs to rows. Do not include raw inputs, raw outputs, client facts or author names.

A capture row requires input_sha256, config_sha256, output_sha256 and status. The first two match the frozen case and assigned arm. Status is scored, timeout or invalid. Failed attempts have null output_sha256 and no rating. Never substitute a retry. Keep failure evidence privately.

For a scored item the rating must repeat its output_sha256 and supply the applicable scores from the eight-dimension rubric, boolean critical, one or two distinct pseudonymous reviewers in a list, and a unique evidence_sha256 over the adjudication record. The test fixture builder in tests/test_counsel_eval.py demonstrates complete synthetic requests without using live outputs.

Attestations must include five explicit booleans: matched, technical_pass, held_out, professional_review and blind_review. Unknown means false. Confirm reviewer independence and relevant qualifications outside this tool. A single adjudication row records the conclusion, not the original independent reviews. Do not claim a blind process merely because opaque IDs exist.

## Interpreting the import

The numerical report uses weighted applicable dimensions normalised to percentages. It averages three repeats per case before equally weighting cases and compares paired case scores using the grouped bootstrap in [counsel scoring](COUNSEL_SCORING.md). Failed and missing attempts count as zero and block comparison. The overall status also blocks a pilot, missing attestations, exact public-input reuse or an adverse numerical result. Only exact recognised public digests can be detected. Reworded public material, compromised blinding, changed manifests and reviewer identity still require independent checks.

A clean import is eligible for independent checking only. No result verifies private performance, legal quality, identity, release authority or actual response provenance. Never publish the private key, blind tasks, captures, reviewer records or raw comparisons.

## Two independent assessments per output

For stricter review use the private CLI action panel. Start with the import object, replace ratings with reviews and adjudications, and add metrics. Keep each assessor blind to both the configuration and the other assessment. The coordinator must separately verify independence, professional qualification and absence of identifying metadata.

- Map each reviewed blind ID in reviews to exactly two records. Each record contains reviewer (a distinct alphanumeric pseudonym), output_sha256, scores, critical and evidence_sha256. Scores use the same applicable dimensions and 0–2 scale. Retain the two original evidence files separately and compute their digests independently.
- If scores or the critical flag differ, record the third independent decision under the same blind ID in adjudications. Use the identical record shape with a third reviewer and separate evidence. Unresolved disagreements remain pending and block the comparison. An agreed pair cannot be overridden.
- For every capture map the blind ID in metrics to elapsed_ms and cost_microunits, both non-negative integers. Select a single reporting currency before the run. One million microunits equals one unit of that currency. Include failed attempts. The report totals attempts, latency and cost separately per arm and reports the mean absolute gap in normalised percentage points for rated pairs.
- Keep the original frozen key digest, input and configuration digests and all attestations. The report validates supplied records only. Neither reviewer identity nor score truth can be verified from hashes. The pilot always remains a pilot, even with perfect synthetic marks.

See tests/test_panel.py for a synthetic pilot, an unresolved disagreement and a 360-slot arithmetic control. Synthetic marks are never evidence of comparative quality.
