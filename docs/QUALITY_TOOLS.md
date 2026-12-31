# Quality tools and review aids

These tools support supervised review of England and Wales contracts. They are offline by default, create draft output only, and never sign, send, file, terminate, waive, admit, settle, pay or approve anything. Every output carries `human_approval_required: true` and `external_action_authorised: false`. Software checks and synthetic evaluations are not legal approval.

## Exit codes and draft flags

For the new quality commands, exit `0` means clean, recorded or no review issue; exit `1` means `review_required`, `invalid`, a flagged item or an unresolved draft; exit `2` means invalid input or a tool error. JSON outputs carry `human_approval_required: true` and `external_action_authorised: false`. The local review server accepts draft decisions only from loopback pages with a JSON content type and a per-run session token shown in the served page.

## Integrated NDA proof of work

- `contract-intel nda-workflow INPUT.json OUTPUT_DIR [--format md|html|json] [--source-root DIR] [--previous-run PREVIOUS_OUTPUT_DIR] [--review-record RECORD.json ...]` — runs one synthetic NDA through intake, extraction, checks, a cited issue register, draft-edit verification, comparison, report export, a local review payload and a handover record. The output directory must be new; it is created with private permissions and existing output is never overwritten. Supplied analysis is labelled `supplied_analysis_not_computed` and software checks are labelled `computed_check`. The command exits `0` when computed checks pass and the draft handover is written, even when human decisions remain open; exit `1` means computed blockers remain and a blocked report is still written; exit `2` means invalid input or an existing output folder. The static `review.html` is a preview only; use `review-ui` with `review-payload.json` to record draft decisions. With `--previous-run`, it re-reviews a new version against an earlier output folder, checks that the new baseline matches the earlier proposed document hash, carries forward unchanged issues and local review-record decisions, reopens changed clauses, and writes `rereview.json`. Repeat `--review-record` for each local draft review record. It never approves wording or takes an external action. See [NDA_WORKFLOW.md](NDA_WORKFLOW.md).

## Evidence checking

- `contract-intel verify-quotes MATTER.json` — checks each quoted citation (maximum 500 characters) against supplied document text. It reports exact, whitespace-normalised, missing, ambiguous, overlong and unsupported citations. It does not authenticate sources or normalise numbers or negation.
- `contract-intel resolve-references MATTER.json` — builds a clause and schedule reference graph. It reports resolved, broken, ambiguous, circular and self references.
- `contract-intel check-completeness MATTER.json` — uses keyword patterns to show which standard clause types appear and which were not found. The confidence labels are structural only.
- `contract-intel build-chronology BUNDLE.json` — sorts dated documents, lists explicit overrides and flags undated or unclear-priority amendments.
- `contract-intel route-cross-border MATTER.json` — flags foreign law, foreign forum, foreign party addresses and non-GBP currency for specialist review.

## Issue and negotiation support

- `contract-intel resolve-issues FINDINGS.json` — groups overlapping findings and selects one primary finding by fixed rules. The overlap rules are examples, not verified legal rules.
- `contract-intel fallback-positions [--clause CLAUSE_ID]` — shows the ranked preferred, acceptable, fallback and walk-away positions for the clause playbook. All entries remain `unverified_at_point_of_use`.

## Reports and local review

- `contract-intel export-report MATTER.json OUTPUT --format md|html|json|docx` — writes a draft review memo and redline table. Existing files are never overwritten.
- `contract-intel review-ui MATTER.json --html` — prints the local review page. Omit `--html` to serve it on loopback only (`127.0.0.1` by default). Non-local binds are refused.
- `contract-intel apply-review-decision MATTER.json --finding-id ID --decision approve_draft|reject|needs_more_facts --output RECORD.json` — writes a draft review record. It takes no external action.

## Traces, providers and source maintenance

- `contract-intel trace-log-record TRACE.jsonl --role ROLE --check CHECK --runtime-ms MS` — appends a validated trace entry. Cost is reported only when the caller supplies rates; no prices are built in.
- `contract-intel provider-config [CONFIG.json] [--role ROLE]` — shows the offline default or a validated provider configuration. Secret values are never stored. Live calls still require explicit approval, a model, a key environment variable and a call cap.
- `contract-intel source-review-note CHANGES.json NOTE.md` — maps changed sources to affected rules and playbook entries. It refuses to write inside `knowledge/` and never edits canonical files.
- `contract-intel check-currentness RULES.json --as-of YYYY-MM-DD` — checks supplied rule dates. Missing dates stay unverified; expired rules are flagged.
- `contract-intel validate-conflicts` — validates the unverified conflict map at `knowledge/authorities/conflicts.json`.

## Evaluation tools

- `contract-intel mutation-check CASE.json DRAFT.json` — changes a quote, date, number or citation and checks that the grader catches the change.
- `contract-intel noise-variants CASE_OR_DOC.json` — generates deterministic reflow, broken-table, hyphenation and OCR-confusion variants.
- Release-only synthetic holdout cases are in `knowledge/agents/evals/holdout_cases.json`. The reviewer template is in `knowledge/agents/evals/HUMAN_RUBRIC.md`.

## Limits

Pattern checks can miss unusual wording or false-positive on quoted material. Completeness and chronology results depend on supplied text and dates. Cross-border and precedence outputs are routing aids only. Every finding and draft requires qualified solicitor review, and current law must be checked at point of use.
