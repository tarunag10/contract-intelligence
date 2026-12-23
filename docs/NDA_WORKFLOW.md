# One-command fictional NDA proof of work

`nda-workflow` connects intake, computed checks, a cited issue register, proposed draft edits, comparison, draft export, a local review payload and a handover record for one synthetic NDA. It is offline, writes only draft output and never changes the source files. It does not approve, sign, send, serve, terminate, waive, admit, settle, pay or file anything. A qualified solicitor remains responsible for every decision.

The fictional inputs are in [examples/nda](../examples/nda/README.md). All names, parties, addresses, emails, wording and hashes are synthetic. The earlier partial example (`trace.json` and `extractions.json`) remains as a negative control and is not used by the complete workflow.

## Run it

Choose a new private output folder outside the repository. The command refuses an existing folder.

```sh
python3 -m contract_intelligence.cli nda-workflow examples/nda/workflow-input.json /tmp/nda-workflow-output
```

Select the memo format with `--format md`, `--format html` or `--format json`. Markdown is the default. HTML is written only when explicitly selected; the output and handover record label the selected format.

## Supplied files

| File | Purpose |
| --- | --- |
| `nda-v1.txt` | Complete fictional NDA, version 1 (Discloser draft). |
| `nda-v2.txt` | Proposed version 2 with two draft edits. |
| `schedule-1-notices.txt` | Notices schedule referenced by clause 12.1. |
| `recipient-brief.json` | Supplied recipient analysis: issues, proposed edits and pending decisions. |
| `discloser-counterproposal.json` | Supplied discloser responses to the recipient issues. |
| `workflow-input.json` | Intake manifest with relative paths and expected source hashes. |

The workflow validates the manifest and supplied analysis, extracts each file with the shared `extract_document` utility, and then runs the existing checks:

- quotation verification for every supplied issue quote;
- cross-reference resolution across the two agreement versions and Schedule 1;
- structural completeness for common clause types;
- chronology for the dated bundle;
- cross-border routing;
- issue precedence grouping;
- exact text verification of every supplied edit against both agreement versions;
- mechanical comparison of the two versions.

Supplied recipient and discloser material is labelled `supplied_analysis_not_computed`. Results from the software checks are labelled `computed_check`.

## Output files

| File | Content |
| --- | --- |
| `inventory.json` | Document inventory, actual hashes and expected-hash match flags. |
| `computed-checks.json` | Quote, reference, completeness, chronology, cross-border and precedence checks plus blockers. |
| `issue-register.json` | Supplied issues with exact citations and computed quote-check results, plus any computed blocker findings. |
| `draft-edits.json` | Proposed wording with exact occurrences in the baseline and proposed versions. |
| `comparison.json` | Mechanical line comparison of both agreement versions. |
| `unresolved-decisions.json` | Supplied pending decisions and open discloser counterproposals. |
| `review-payload.json` | Payload for the existing local review UI. |
| `review.html` | Static local review preview with each finding beside its quoted clause. |
| `review-memo.md` (or `.html` / `.json`) | Draft review memo in the selected format. |
| `handover.json` | Structured handover with blockers, unresolved decisions, next actions, source-hash recheck and format labels. |
| `handover.md` | Readable handover summary. |

The output folder is created with mode `0700` and every output file has mode `0600`. Existing output is never overwritten. Every JSON output carries `human_approval_required: true`, `external_action_authorised: false` and `draft_only: true`.

## Actual clean run

A local run on 22 December 2026 returned exit code `0` and status `DRAFT_FOR_SOLICITOR_REVIEW`:

- 3 supplied files were available and matched their expected SHA-256 hashes.
- 2 supplied issues had quotes that matched the extracted text exactly (`matched_exact`).
- 6 references resolved, with 0 broken references.
- 14 common clause types were found, with 0 missing.
- Chronology passed with 0 conflicts, and cross-border routing found 0 flags.
- Comparison found 2 changed lines, matching the 2 proposed edits.
- Both proposed edits appeared exactly once at the baseline and proposed positions.
- 4 supplied decisions or counterproposals remained unresolved for human review.
- 0 computed blockers were recorded.
- Source files were unchanged after the run, and two runs in different new folders produced byte-identical output files.

These results show deterministic software checks on synthetic text. They do not prove legal completeness, enforceability, authority or a current-law position.

## Variant results

| Variant | Exit code | Result |
| --- | --- | --- |
| Clean supplied bundle | `0` | `DRAFT_FOR_SOLICITOR_REVIEW`, 0 computed blockers. |
| Missing notices schedule entry | `1` | `BLOCKED_OR_PROVISIONAL`; `missing_required_document_role` and `reference_check_failed`. Report and handover are still written. |
| Missing schedule file | `1` | `BLOCKED_OR_PROVISIONAL`; inventory records `source_missing`. |
| Changed source file after intake | `1` | `BLOCKED_OR_PROVISIONAL`; `source_hash_mismatch` for the changed file. |
| Existing output folder | `2` | Error; existing output is left unchanged. |
| Invalid input JSON | `2` | Error; no output folder is created. |

## Local review and handover

The static `review.html` preview has no session token and does not record decisions. To record draft decisions locally, serve the generated payload through the existing local-only review server:

```sh
python3 -m contract_intelligence.cli review-ui /tmp/nda-workflow-output/review-payload.json --record /tmp/nda-workflow-output/review-record.json
```

The server binds to loopback only and requires the per-run page token and JSON requests. Recorded decisions are drafts for review, not approvals. No decision was recorded automatically by `nda-workflow`.

For a real matter, use an approved private runtime and replace the plain-text synthetic inputs with the authorised pack. PDF extraction and OCR remain separate explicit steps. Check current law at point of use and obtain qualified solicitor review.

## Offline review desk

From an authorised checkout, choose a new private output directory and run:

```sh
python -m contract_intelligence.cli nda-workflow examples/nda/workflow-input.json ../fictional-review --desk
```

Open `desk.html` locally. It embeds the extracted texts, including the supplied proposed version, so keep the file private. No server, model, JavaScript, remote resource or plugin is required. Use the issue links to inspect source texts, compare original and proposed language and expand individual open decisions. This is a read-only snapshot. It does not record decisions, generate advice or edit contracts. A document hash change detected at the final check aborts the run and discards the output directory to avoid conflicting reports. Missing sources still produce a blocked report. Without the flag the output file list stays unchanged.

For an installed wheel use `contract-intel validate --reference-bundle` and supply a separate copy of the fictional input pack. Plain `validate` checks the full repository, including files outside the wheel.

### Download the fictional examples

Use GitHub's **Download raw file** button on [the complete review](../examples/nda-desk/NDA-complete.html) or [the missing-schedule review](../examples/nda-desk/NDA-missing-schedule.html). Open the downloaded HTML locally. Each is a self-contained synthetic snapshot. The second omits the schedule file while retaining its manifest entry.
