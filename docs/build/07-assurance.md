# Assurance and delivery · B00, B01, B11, B14, B18–B20

[Queue](01-queue.md) · [Existing Word limits](../WORD_REDLINING.md) · [NDA expectations](../NDA_WORKFLOW.md) · [Evaluation](08-evaluation.md)

All checks below are requirements for future evidence. A historical pass applies only to its tested revision. Distinguish unit, integration, native application, actual host, security, legal review and live comparative evidence. Record skipped, unavailable and inconclusive outcomes separately.

## Baseline commands

In a disposable authorised checkout with development and document dependencies, follow docs/SETUP.md and .github/workflows/checks.yml. Inspect current command help first. From repository root on a POSIX test host:

```sh
python -m contract_intelligence.cli validate
python tools/sync_reference_bundle.py --check
python tools/check_release_docs.py
PYTHONPATH=src REQUIRE_STRUCTURED_PDF=1 python -m unittest discover -s tests -v
workdir=$(mktemp -d)
python -m contract_intelligence.cli nda-workflow examples/nda/workflow-input.json "$workdir/nda"
```

Use a fresh child output on every run. The source-tree PYTHONPATH in that command must never leak into wheel testing. Record dependency constraints and interpreter. Reproduce CI on Python 3.10, 3.11 and 3.12 with real PDF and OCR tools in dedicated jobs, clean minimal installation refusal for absent extras, dependency audit, static checks, CodeQL and release packaging. Extend versions only after verification.

### Status compatibility and first standalone acceptance

- Inventory literal strings and generated values across skills, templates, schemas, validators, reports, CLI, UI, reference bundle and adapters. At the baseline SKILL.md and core/EVIDENCE_AND_RISK.md use DRAFT_FOR_SOLICITOR_REVIEW. Check knowledge/workflows/ROUTER.md and skills/{setup,contract-core,commercial-contracts}/SKILL.md for DRAFT_FOR_PROFESSIONAL_REVIEW. Emit DRAFT_FOR_SOLICITOR_REVIEW as the common machine draft value for the existing contract. Accept the professional alias explicitly at supported legacy boundaries. Distinguish display localisation from machine state. Document any version-specific projection. Never turn unknown into ready.
- Run examples/nda/workflow-input.json through both CLI and the first standalone browser workflow, model disabled. Compare source IDs, quote locators, coverage, decision links, blockers, status and normalised handover. Save input hashes before and after. Omit only declared differences such as private paths or run time. Do not require a live provider.
- Copy the bundle to a fresh test directory. Remove the notices schedule entry in one variant and remove schedule-1-notices.txt in another. Expect BLOCKED_OR_PROVISIONAL in every adapter, including alias round trips. Check strict outcome 1 and missing_required_document_role plus reference_check_failed for the entry case, source_missing for absent bytes. Keep report and handover. Confirm the older partial trace/extractions fixture remains a separate negative control.
- Disconnect networking, restart, reopen both exports and navigate from issue to source. Test keyboard-only operation, logical focus after errors, announced job progress and error summaries, text equivalents for colour-coded states, reflow at narrow width and zoom. Ensure no public network traffic, overwrites or unlabelled missing evidence.

## Word fidelity ladder

The baseline has native WordprocessingML revisions for restricted matching structures in word_redline.py, separate from the redline table in report_export.py and text comparison in compare.py. Preserve all current safe refusals until evidence supports changing each. Use `python -m contract_intelligence word-redline` with three distinct private paths. Do not run a second independent engine for the app.

1. Create an independent OOXML projection oracle in tests/test_word_redline.py or a helper that does not use the writer's diff or reconstruction. Accept new insertions and suppress new deletions for the revised view. Reverse for the original view, including deleted text and whitespace. Compare paragraph order, table coordinates, text, runs and formatting against independently authored expected files. Verify relationships and unchanged package parts separately. Avoid comparing whole ZIP bytes after Word re-saves.
2. Positive pairs: one word, repeated words with unique anchors, split runs, punctuation, preserved spaces, Unicode, unchanged formatted text, matching table cell and identical headers and footers. Example: same table row 2 column 2 changes “30 days” to “45 days”. No other cell, style or header changes. Check unique revision IDs and author labels.
3. Negative pairs: inserted row, removed paragraph, unsupported move, altered header, changed formatting, ambiguous repeated text, existing revisions, comments, fields, links, notes, signed packages, embedded objects, corrupted ZIP, excessive expansion and over-limit paragraphs. Refuse unsupported pairs with a reason and no partial output. No fallback that silently flattens content.
4. Expand in stages: stable structural anchors, paragraph insert/delete, lists and numbering, table edits, existing revisions, comments and replies, selective accept/reject, counterparty comparison and metadata inspection. For every stage add both projections, unsupported combinations and preservation tests first. Never discard earlier revisions to make a test pass.
5. Open fresh copies of the table fixture in Microsoft Word. Reject all newly generated changes in one and accept them in another. Save, reopen and verify original and revised semantics respectively, including layout and no repair prompt. Record platform, Word build, tool version, fixture hashes and observations. Test other editors separately. XML-only success is insufficient to claim Word interoperability.

## Python and Lean controls

Pin formal/lean-toolchain to the project's established 4.19.0 baseline unless separately migrated. Earlier standalone Cap.lean evidence used another toolchain. Update formal/README.md to preserve historical context and link the actual CI result. Do not claim the pilot as part of the Lake build. Keep the operating mnemonic separate from the prover.

```sh
cd formal
lake build
lake env lean Audit.lean
```

Follow .github/workflows/contractreview-verification.yml for forbidden-command checks, bridge unit tests, real executable tests and drift artifacts. Add formal/ContractReview/Liability.lean, FeePeriods.lean, Renewal.lean and CommercialTests.lean, import into built targets, include every theorem in Audit.lean and extend formal/Main.lean via a versioned interface. Preserve existing evidence commands and invalid-input behaviour. Reject sorry, admit, unreviewed axioms and proof bypasses. Review actual dependencies of each theorem. Mark unavailable builds LEAN PROOF NOT RUN.

| Explicit model | Property | Independent test vectors |
|---|---|---|
| Natural minor units, single currency | min(claim, cap) bounded by both, identity below cap, monotone | zero cap, zero claim, equal, one over, very large values |
| Shared pool, ordered eligible claims | payment = min(claim, remaining), cumulative paid ≤ initial pool, remaining + paid = initial | pool 100, claims 70/50/5 → 70/30/0, remaining 0 |
| Nested subcap consuming aggregate | payment bounded by category and overall remainder, decrement each once | overall 100, category 30, category claim 50 then ordinary 80 → 30 then 70 |
| Independent pool or explicitly excluded claim | branch never consumes unrelated capacity unless explicitly modelled | compare nested vs independent limit, omitted classification blocks |
| Fees with supplied [start,end) interval | start included, end excluded, no double count between adjacent windows | start−1, start, end−1, end, no fees, paid vs payable, negative credits require explicit policy |
| Renewal arithmetic | defined notice cutoff satisfies agreed offset and boundary convention | 30 days, day before/on/after, leap day, month end, insufficient history |

Use explicit category and allocation rules. Uncapped is not zero or an invented large integer. Missing coverage, currency conversion, civil-calendar conventions, service rules and legal applicability are outside the proof unless separately specified. Never use saturating subtraction to hide a date before the chosen epoch. Keep calendar conversion and holiday data in separately tested adapters. Demonstrate counterexamples: two claims of 80 under per-claim 100 can total 160, unlike one aggregate 100. Changing the interval endpoint can include a boundary payment twice.

Check Python calculations.py and deadlines.py against a separately authored finite enumeration oracle and Lean executable on identical canonical inputs. Generate seeded cases, compare exact integers and invalid states, preserve minimal disagreements and test malformed JSON, bounded sizes, unknown labels, timeouts and missing executable. Never report formal success from Python fallback.

## Distribution matrix and rollback

1. Build wheel from the candidate SHA, install non-editably into a new environment, change to an unrelated empty directory, unset PYTHONPATH and avoid inherited site packages. Verify imported module locations and knowledge_paths.py resolution under the installed distribution. Compare required relative resource paths and SHA-256 hashes with canonical files. Remove a required resource in a disposable copy to prove detection. Exercise validate, fallback lookup, profile routing, NDA with copied fixtures, optional dependencies absent/present and the app extra. A checkout can mask missing assets.
2. For each supported adapter test root and nested entry, installation from packaged files, no workspace and actual policy loading in a fresh plugin conversation. Use a temporary synthetic reference marker plus role and missing-schedule checks. Collect host build, loaded package version/digest and observable result privately. Manifest validity alone is insufficient. Remove marker in production and retest a real reference. Mark unavailable hosts unverified.
3. Version project, plugin manifests, schema readers, bundled references and knowledge independently where needed. Follow docs/RELEASE_RUNBOOK.md. Compare README and docs/FEATURE_INVENTORY.md to the validator, record commit, lockfiles, artifact checksums, migration matrix, known limitations and test evidence. Scan unpacked archives for personal data, secrets, proprietary prompts, private overlays, run outputs and evaluation keys. Package only explicit allowed paths.
4. Exercise upgrade on a copy, verify pre-migration snapshot and audit history, test rollback of both database and knowledge versions and verify earlier artifacts remain readable. Block on destructive downgrade, private leakage, unsupported claims or failed regression. Keep the previous verified release available. No automatic publication, deployment or installed-plugin update.
5. Existing LICENSE governs. Document a maintainer decision before any expanded distribution grant. Options include permissive or reciprocal software licensing, separate rights for authored precedents, or continued restricted distribution. Review third-party document rights separately. No plan entry changes permissions.
