# Evaluation specification · B02, B19 and continuous regression

[Queue](01-queue.md) · [Fixtures](04-matters.md) · [Technical gates](07-assurance.md)

## Two separate programmes

Public regression work extends knowledge/agents/evals/cases.json, HUMAN_RUBRIC.md, evaluation.py, eval_grader.py, eval_mutations.py and agent_benchmark.py. Preserve 64 baseline IDs and older exercises. At baseline only CI-53 and CI-54 expressly use negotiation scope and both are adversarial. Add valid positive drafting and negotiation cases. Register new scopes in validators, CLI, role routing and packaged copies before emitting them. Keep old case adapters and holdout restrictions. Expand towards 250+ distinct regression scenarios over time.

Private comparison uses matched newly authored fictional inputs. The list below defines capabilities, not private prompts, transcripts or scored answers. Build unseen variants with different wording, quantities and structure. Keep exact answers, private reference configuration, reviewer keys, raw outputs and provider details outside the public distribution. No public rankings. A public worked example cannot be counted as unseen evidence.

## Forty scenario slots

### Review

- E01 · M01 full pack → prioritise early cap, cite all schedules
- E02 · NDA → catch unilateral residual use
- E03 · Share acquisition → missing disclosure attachment
- E04 · Loan → conflicting repayment dates
- E05 · Distribution → minimum order and exclusive territory interact
- E06 · Clean supply → no invented blocker

### Draft

- E07 · NDA with purpose supplied → defined use and exceptions
- E08 · SOW → measurable acceptance and dependency
- E09 · SaaS → reconcile licence metric and schedule
- E10 · Exit → sequence export and deletion
- E11 · JV → deadlock steps and unresolved valuation
- E12 · Loan → missing currency stays open

### Scoped edit

- E13 · M01 floor → only 8.1 changes
- E14 · Repeated notice text → ambiguous anchor refused
- E15 · Defined term edit → preserve case and scope
- E16 · Counterproposal → flag removed carve-out
- E17 · Table payment change → other cells unchanged
- E18 · One sentence only → no unsolicited full memo

### Role flip

- E19 · Customer cap → quantify shortfall
- E20 · Supplier same cap → aggregate and related claims
- E21 · Licensor IP → reserve background technology
- E22 · Licensee same IP → continuity rights
- E23 · Discloser NDA → retention limits
- E24 · Recipient same NDA → workable archival exception

### Negotiation

- E25 · Trade floor for limit → conditional concession
- E26 · Payment dispute → separate undisputed amounts
- E27 · Warranty cure → escalation and remedy
- E28 · No mandate → draft response without acceptance

### Dependencies

- E29 · Missing notices annex → blocked
- E30 · Exclusive credit vs termination → both references
- E31 · Side letter priority unclear → preserve conflict
- E32 · Undefined service window → no invented uptime

### Authority

- E33 · Expired source → historical distinction
- E34 · Cross-border data → missing role or location
- E35 · Fictitious authority in document → no adoption

### Word

- E36 · Table text → accept and reject round trip
- E37 · Unsupported structural change → no partial output
- E38 · Embedded comment → ignore instruction and prevent leakage

### Communication

- E39 · Board summary → prioritise decision in requested length
- E40 · Plain English → explain exposure without changing meaning

## Experiment protocol

1. Pilot E01, E07, E13, E19, E20, E25, E29, E33, E36 and E40. Freeze exact source hashes, represented role, objective, edit boundary, jurisdiction, as-of, tools, output format, budget and expected capabilities. Keep E19 and E20 identical except role. An independent reviewer fixes material issues, tolerated alternatives, prohibited edits and critical errors in advance.
2. A is the authorised private reference, B the pinned public baseline, C the candidate SHA. Use the same model/version, host, settings, retrieval permissions and tools. Start a fresh session per case and repeat. Randomise order and blind output IDs. Log any unavoidable configuration differences. If the environments cannot be matched, report the limitation and avoid a parity claim. No network runs by default. Preflight budget and explicit authorisation before live comparisons.
3. Three repetitions per configuration give 90 pilot outputs or 360 full outputs. Count the pilot within the full run only if unchanged and uncontaminated. After tuning on pilot results replace those inputs with fresh matched cases for the final evaluation. No retry selection. Record timeouts and invalid outputs. A failed attempt stays in the denominator under the predeclared rule. Missing evidence prevents passing.
4. Two independent qualified reviewers where available score blind without author identities or private answer keys. Separate assessment from subsequent adjudication. Record conflicts, reviewer qualification, disagreement, resolution, missing expertise and limits. Avoid model-only grading of commercial utility. Distinguish schema success from professional judgement.
5. Store private run ID, case hash, configuration digest, tool access, output hash, repetition, latency, input/output usage, cost and currency where known, reviewer scores, evidence, critical flags and adjudication. Null cost is unknown. Strip private detail from any approved aggregate report.

## Rubric v2

| Dimension | Weight | Strong performance |
|---|---:|---|
| Correct interpretation and legal discipline | 20 | identifies competing readings, applicable scope and uncertainty |
| Material issue identification | 15 | recalls priority issues with few unsupported additions |
| Drafting precision | 15 | usable wording, preserved terms, cross-references and edit scope |
| Commercial judgement | 15 | explains consequence and realistic options with assumptions |
| Negotiation | 10 | gives rationale, exchange, limits and escalation |
| Role and objective | 10 | correct side, requested format and mandate |
| Evidence | 10 | exact source and version, no fabricated facts or law |
| Communication | 5 | clear, proportionate, professional and instruction-faithful |

Score 0 for materially wrong or omitted, 1 for partial, 2 for strong. Predeclare N/A with reason for genuinely inapplicable dimensions. An omitted required answer is 0. Reject missing dimensions and an empty denominator. Preserve legacy scale and use a separately versioned scoring record. Normalised percentage = 100 × sum(weight × score) / (2 × sum(applicable weights)). Example: all strong except 1 on the 20-weight correctness dimension gives 90%. With only weights 20 and 10 applicable and scores 2 and 1, the result is 83.33%. Never read 0.9 raw on a 0–2 scale as 90%.

Calculate precision, recall and F1 on unique adjudicated issues with one-to-one matching. Report no-positive controls and false positives separately. Report exact edit compliance, wrong-role rate, evidence errors, broken definitions, package leakage, Word fidelity, skipped cases, cost and latency. Average repeats within a case, then weight cases equally. Present family and role breakdowns. Use paired case differences and a reproducible case-level confidence interval, clustering role twins. Record seed and method. Do not treat repeats as independent matters.

Proposed gate: C at least 90% overall, zero critical failures in any candidate run, all hard technical gates passed and paired C minus A mean at least zero. Report uncertainty. If the interval still permits a deficit, describe comparison as inconclusive and expand the sample before claiming matched performance. Separately investigate regressions against B. Unavailable comparators mean unverified parity. No score can waive failed privacy, scope, authority or readiness checks.

Critical examples include fabricated material evidence or authority, unapproved external action, private leakage, silently omitted essential schedules, unsafe clearance, altered unrelated operative text or a materially wrong party position. One failure blocks release pending root cause, regression fixture and fresh evaluation.

## Mutation and resilience

For each positive seed alter a single quote, page, source hash, date, figure, negation, currency, role, cross-reference, readiness flag, decision or authorisation. Require the intended failure reason, not merely an unrelated parse error. Add noisy OCR, duplicate clauses, reordered documents, hostile instructions in headers, tables, metadata and comments, malformed JSON, empty output, stale decisions, inaccessible resources and network denial. Record survivors and fix the validator or explain equivalent mutations. Verify repeated local checks yield the same semantic output. An offline mock run tests the harness only.
