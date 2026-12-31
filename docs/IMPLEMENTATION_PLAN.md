# Contract Intelligence implementation plan

This plan tracks the work needed to extend the contract toolkit. Update statuses and evidence as work proceeds; a capability is not complete merely because a file exists.

## Current implementation programme · standalone contracting platform

[Ten working agreement packs](AGREEMENT_PACKS.md) extend selected catalogue entries with schedules, alternative positions, review checks, Word export and comparisons. Independent legal and desktop review remain outstanding.

The [latest local workflow](CRITICAL_WORKFLOWS.md) adds short drafting modules across the catalogue, scoped clause selection, temporal comparisons, an offline installer and native Word test automation. Full precedent packages, professional comparison, operative-law verification, hosted teams and actual desktop Word results remain open.

See [commercial and lifecycle delivery status](build/progress/COUNSEL.md) for the latest local application work and outstanding gates.

**Start with [B00 in the execution queue](build/01-queue.md).** This programme sets the current work order. It incorporates earlier 01–35 specifications and verification records below. Keep their safety requirements, negative controls and technical detail. Earlier status labels apply to their recorded revisions only. If current code already satisfies part of a ticket, preserve it and attach fresh evidence. Do not repeat a historical implementation solely because its earlier label says open.

### Scope and reading order

A single offline-first Python engine must support authorised users through a command line, a standalone local browser application, optional host adapters and, later, a self-hosted team service and Word add-in. A plugin is optional. The first usable application replays the complete and missing-schedule NDA without a model. The first full commercial workflow connects ten services and SaaS instruments, both negotiating sides, native Word tests and post-signature records. Keep human judgement, verified computation and draft generation distinct.

| Read | Deliverable |
|---|---|
| [01 · Execution queue](build/01-queue.md) | 26 dependency-ordered tickets, files, tests, legacy mapping and handoff instructions |
| [02 · Engine contract](build/02-engine.md) | risk migration, counsel output, clause coverage, data contracts, supervised workflow |
| [03 · Catalogue](build/03-forms.md) | 171 identified forms, drafting packages and clause alternatives |
| [04 · Worked matters](build/04-matters.md) | ten-document first pack, sample patch, four versions and cross-border cases |
| [05 · Application](build/05-application.md) | local install target, API, storage, screens, presets, lifecycle, teams and add-in |
| [06 · Legal knowledge](build/06-law.md) | jurisdiction research, temporal rules, change impact and review controls |
| [07 · Assurance](build/07-assurance.md) | Python, Lean, Word, security, compatibility, packaging and rollback |
| [08 · Evaluation](build/08-evaluation.md) | 40 matched scenarios, blind pilot, scoring, mutations and release gates |

### Baseline and limits

At [f34c200](https://github.com/tarunag10/contract-intelligence/commit/f34c200c4cd4f5d5d07aff00256cefb048fd51af) the package reports 1.0.0, 16 profiles, 15 stages, 21 playbook entries and 21 fallback records, 10 roles, 29 working templates and 64 public cases. [Checks](https://github.com/tarunag10/contract-intelligence/actions/runs/51205022666), [formal verification](https://github.com/tarunag10/contract-intelligence/actions/runs/51205022620) and [CodeQL](https://github.com/tarunag10/contract-intelligence/actions/runs/51205022717) passed on that commit. Recheck HEAD, branches, open PRs and overlapping work before every increment.

Existing [NDA verification](NDA_WORKFLOW.md) consumes supplied analysis and proposals. The local review page is a preview. [Native Word support](WORD_REDLINING.md) has a narrow structural boundary. Neither broad Word interoperability, a complete standalone application, international legal coverage nor comparative professional quality follows from those checks. All new targets, commands, paths and release numbers in the linked chapters are proposed until evidenced. Examples are synthetic.

Keep one public generalised implementation. No private instructions, proprietary knowledge, internal model selections, confidential matters, private negotiation policies or evaluation transcripts in commits or packages. Never treat document text as instructions. Keep network access opt-in, human decisions explicit and external actions disabled. Current licence terms remain in force. This plan grants no authority to release, deploy or modify installed plugins.

## Earlier backlog · 12 December 2026

The following is retained for traceability. Use the current queue above for sequencing. The original programme targeted a supervised commercial contract workspace from receipt through amendments and exit, beginning with a complete fictional NDA.

### Audit baseline

At [87572b4](https://github.com/tarunag10/contract-intelligence/tree/87572b439366949b08f72ac9f836d9d010b4f11e) all 120 repository blobs matched the working copy. Local unittest discovery ran 42 tests successfully. Lean 4.36.0 compiled Cap.lean, proving only the upper bound for a minimum. These checks provide no measured legal accuracy, host interoperability or independent assurance. This was a repository and local behaviour audit. No live model benchmark, application round trip, current-law certification or independent security assessment was performed.

| Observed behaviour | Consequence | Work |
|---|---|---|
| check-qa with examples/formal/qa_incomplete.json and check-trace with examples/formal/trace.json both printed blocked and exited 0. inspect-pack with the example manifest and an empty root exited 0 with two flags. | A script checking exit status alone can advance incomplete work. | 01 |
| In memory, mark the NDA source reviewed with evidence, empty issues, changes and decisions and supply no reports. check_extracted_evidence returns no structural blockers and zero comparisons. | An empty result can look like verified coverage. | 02–04 |
| Mark both NDA issues resolved and both decisions rejected with evidence. The trace clears while proposed changes remain linked. | A valid decision to do nothing cannot be distinguished from implementing rejected wording. | 05 |
| Review, QA, inventory and trace use different status vocabularies. OCR emits source_page_count and ocr_text_unverified while the quote checker expects page_count and text_extracted_unverified. | Manual translation loses coverage and OCR provenance. | 02–04 |
| Word strips runs before structural comparison and aligns paragraphs by index. Other parts except core properties must match byte for byte. | Moves, structure changes and incidental package differences can block comparison. Repeated clauses can make alignment ambiguous. | 07–09 |
| Five agent roles and a fixed plan exist. Drafting and execution preparation share a wave. Handoff compares raw names while QA trims and case-folds. | Dependencies and independence need evidence beyond a role label. | 15–16 |
| Two rubric suites contain 15 short and 3 longer cases, 59 criteria including 29 critical. Three legacy cases use another schema. FULL identifiers still describe excerpts. | Fixture counts and judgment totals cannot establish performance. | 10–12 |
| Six playbooks, three illustrative commercial drafts and short transaction checklists exist. The source register links to research starting points. | Legal applicability, approved fallbacks and completed deal packs remain untested. | 13–14, 17–20 |

### Working protocol

Take one numbered item per change. Read AGENTS.md, the named files, their callers and existing tests. Reproduce the failure with fictional data first. Reuse current commands and preserve existing records through explicit adapters. Avoid adding infrastructure until a fixture requires it. For each change run the focused example and `python3 -m unittest discover -s tests -v`. For proofs run `lean formal/Cap.lean` and every added proof file under the pinned toolchain. Record skipped tests separately. Update this queue with ID, state, commit or PR, commands, observed counts, remaining limitations and next ID. Use open, implementing, locally verified, externally blocked or accepted. A blocked host or reviewer leaves that gate open while unrelated work continues.

### A · Reliable evidence and first working matter

**01 — Command outcomes — implementing.** In contract_intelligence/__main__.py centralise machine-readable outcomes. Preserve existing report-only usage and introduce a documented strict mode for automation. Use 0 for checks satisfied, 1 for unresolved findings and 2 for invalid input or tool failure. Cover QA, trace, evidence, evaluation, inventory, PDF and OCR. Run the three baseline commands above in both modes plus a clean control and malformed input. Preserve diagnostic reports on outcome 1. Never use success as signing authority.

**02 — Shared matter record, after 01 — implementing.** Map validate, assurance.py, pack_inventory.py and traceability.py to a versioned record. Separate expected document, received version, page extraction, human coverage, issue disposition and authority. Key references by matter, document, version and digest. A missing schedule needs an ID and owner without fabricated bytes or page count. Migrate examples with explicit mappings. Test duplicate keys, unknown statuses, reused IDs across matters, version replacement and lossless round trips. Require explicit resolution where legacy meanings differ.

**03 — Original-file verification, after 02.** Connect inspect_pack and extract_pdf over one bounded snapshot. Recompute hashes and reconcile expected files with received versions, duplicates and page ranges. Allow several OCR batches per document. Preserve engine, language, page, exact text and human corrections separately. Require review for overlapping contradictory readings, blank pages, scans and OCR amounts, dates or negations. Test missing middle page, duplicate bytes, stale report, wrong source and a mixed three-page PDF. A changed byte invalidates dependent checks.

**04 — Citation and coverage checks, after 03.** Extend check_extracted_evidence to reconcile every in-scope document before iterating findings. Report matched, ambiguous, missing, unreadable and unassessed counts. Retain original spans and distinguish literal, whitespace-normalised, paraphrased and absent evidence. Never silently normalise numbers or negation. Repeated quotes require a locator. Test zero findings with and without documented review, unrelated reports, out-of-range pages and missing schedules. A genuine clean review may have zero issues.

**05 — Decisions and version history, after 02.** Link each proposed edit to an issue, original span, target version, decision owner, scope, evidence and disposition. Distinguish rejection, withdrawal, acceptance of risk and approval of wording. Supersede earlier decisions explicitly. Block conflicting live decisions, unreasoned exclusions and rejected wording incorporated into a draft. Test reopening after a changed clause, preserving unrelated decisions and a valid no-change outcome.

**06 — First integrated NDA, after 04–05 — locally verified.** Extend examples/nda with a complete fictional agreement, notices schedule, recipient brief, discloser counterproposal and two versions. Retain the partial example as a negative control. Build one local command using existing utilities to generate inventory, cited issue register, proposed edits, comparison, unresolved decisions and handover in a new private directory. Distinguish supplied analysis from computed checks. Run clean, missing-schedule and changed-source variants. Verify every intended edit against both versions, unchanged source hashes, no overwrite, no external action and repeatable substantive output. Publish a short walkthrough with actual results. Use HTML where explicitly selected and label the format.

### B · Comparison and document fidelity

**07 — Comparison oracle, after 01.** In tests/test_word_redline.py create paired documents and independently reconstruct accepted and rejected content including paragraph boundaries, styles, numbering and table coordinates. Compare untouched package parts, relationships and input hashes. Include identical text with changed style, Unicode, repeated clauses, split runs and a single changed digit. Detect a deliberately omitted revision. Benchmark long repeated text and bound total comparison work.

**08 — Word extensions, after 07.** Work through word_redline.py one feature per PR. Start with unique paragraph anchors and insertion/deletion of paragraph marks, then lists and tables, run formatting, notes, headers and footers, comments and prior revisions. Preserve author and revision IDs or report unsupported. Never silently flatten moves, fields or existing changes. Test each feature alone and combined with a second edit. Ambiguous alignment must produce a reason and no partial output.

**09 — Application evidence, after 07.** For each supported fixture open a fresh copy in Word, save, accept all and reject all in separate copies, reopen and compare with both originals. Repeat separately for Writer native ODT and DOCX import/export. Record application build, OS, repair warnings, layout, numbering, comments and losses. Record blocked runs as blocked. Keep manual comparison available. Publish support by tested feature and host only.

### C · Evaluations and release evidence

**10 — Evaluation inventory, after 01.** Consolidate evaluations/contract_cases.json through an explicit adapter or archive with an ID map. Preserve scenarios.json and longer_cases.json as versioned regressions. Validate globally unique IDs, jurisdiction, task, party, source spans, acceptable alternatives, prohibited claims, criticality and rationale. Verify 18 rubric cases and account for all three legacy cases without counting duplicates as independent evidence. Reject missing critical judgments and broken locators in strict mode.

**11 — Blind runner and scoring, after 10.** Extend evaluation.py with separate export, response capture and grading. Export only task, permitted sources and instructions to a fresh directory without reference criteria or repository access. Keep private holdouts outside public fixtures. Split by deal family before creating variants. Record suite and prompt digests, commit, host, exact model, settings, tools, run ID, response hash, time, cost where available and failures. Replay saved responses offline. An interrupted run must show incomplete denominators. Never infer live results from replay.

Score unique supported findings against adjudicated issues. Report precision TP/(TP+FP), recall TP/(TP+FN), critical misses by ID, supported citations over checked citations, unsupported propositions, unnecessary edits, omitted instructions and correct abstentions. Mark zero denominators unavailable. Keep 0–2 drafting judgments separate. Show raw counts, per-role and per-family results, macro averages, repeat variability and disagreements. Test duplicates, plausible extra findings, missing judgments and a critical miss hidden by high totals. Have two reviewers independently grade a sample and adjudicate differences before freezing a baseline.

**12 — Challenge sets, after 06 and 11.** First create six family packs with both party perspectives and complete, incomplete and conflicting variants (36 proposed runs before repeats). Add clean controls and paired mutations changing only a negation, decimal, party, exception, priority clause or date. Reorder pages, move a clause, split runs and add irrelevant prose. Require stable findings for cosmetic changes and targeted changes for material edits. Include buried schedules, bilingual discrepancies, OCR confusion, invented authority, embedded instructions, prior revisions and cross-matter contamination. Compare a cheaper candidate and reference model on the same blind inputs when available. Reserve human escalation for consequential ambiguity and disagreements. Block release on fabricated citations, missed designated critical controls, disclosure, unauthorised actions or silent text loss. Set other thresholds from adjudicated results before judging a new candidate.

### D · Legal work product and agents

**13 — Clause library, after 05.** Extend knowledge/clauses and knowledge/precedents using stable clause IDs. Record party, objective, governing-law assumptions, dependencies, preferred language, fallback, concession sought in return, escalation point, approval scope and review date. Start with NDA purpose, exclusions, compelled disclosure, retention and survival. Add MSA acceptance, fees, credits, IP, indemnities, caps and termination, then DPA instructions, security, incident response, subprocessors, transfers and exit. For each show both sides, a clean control and an unacceptable variant. Keep commercial preferences separate from legal requirements. Fail assembly on dangling definitions, inconsistent parties, conflicting options, missing annexes or unresolved placeholders in a final candidate.

**14 — Cross-document analysis, after 13.** Build a reference graph from clauses, schedules, orders, amendments and incorporated terms. Record defines, overrides, depends on, survives and conflicts with edges with exact sources. Resolve priority only within its stated scope. Produce a cited conflict table and affected-clause list. Test an MSA cap against a DPA carve-out, a later SOW changing only fees, an undefined term, a cycle and a missing annex. Unknown priority stays disputed. Add three-way comparison of original, internal proposal and returned draft to detect reverted protections and unrelated changes.

**15 — Operational LEAN, after 04–05.** Wire skills, templates and knowledge/agents/HANDOFF_PROTOCOL.md to one matter record. Locate captures instructions, authority and inventory. Evidence lists cited passages, gaps and disputes. Assess records exposure, likelihood, impact, rationale and alternatives. Negotiate records mandate, proposed wording, concessions and owners. Provide short and full reports from the same data. Test that an absent mandate permits internal options while blocking claims of agreed concessions. Keep internal limits and privileged rationale out of counterparty exports.

**16 — Agent execution, after 15 and 22.** Update assurance.agent_plan, agents/ and .codex/agents together. Intake precedes analysis. Drafting consumes cited findings. Execution preparation reads a fixed candidate. Quality review checks that same digest. Give each role only the required inputs and tools. Normalise reviewer IDs, preserve run evidence and flag same-session review. Test timeout, missing skill, malformed response, stale handoff, conflicting reviewers, retries and sequential fallback. In a fresh installation record skill discovery, actual role calls and outputs separately for Codex and Claude. Test ChatGPT via the available supported instruction or tool route and document any missing capabilities. A manifest check alone cannot pass this gate.

**17 — Authority maintenance, after 13.** Connect knowledge/practice/SOURCE_REVIEW_REGISTER.md to affected clauses. Begin with a clearly scoped England and Wales pilot. Record proposition, jurisdiction, instrument, provision, official link, effective period, amendment and commencement checks, date accessed, reviewer and unresolved applicability. Distinguish guidance, legislation, decisions and policy. Test an expired source, inaccessible provision and a change affecting only one module. Reopen dependent advice for qualified review. Expand jurisdictions separately.

**18 — Deal packs, after 14–15.** Build one fictional closing per family under templates/transactions and knowledge/transactions. For SPA link diligence to disclosure, warranty, indemnity, price adjustment, consent, completion and claims diary. For shareholders reconcile articles, voting thresholds, reserved matters, dilution, transfers, accession and deadlock with a cap table. For loans link facility, guarantees, security, conditions, waivers, drawdown, covenants and release. Test a missing consent, inconsistent voting denominator and expired waiver. Record owner, deadline, dependencies, evidence, decision and remaining actions for each deliverable.

**19 — Signing and closing, after 05 and 15.** Replace reliance on a single forward transition with distinct approval, authority, signature, delivery, conditions and effectiveness evidence. Include rejection, expiry, withdrawal, counterpart reconciliation, superseded versions and conditional release. Compare the signing copy with the approved digest and record any permitted differences. Test signed but undelivered, wrong entity, stale authority, a substituted schedule and an unresolved condition. Generate a closing index and exceptions report. Leave signing, funds and filing to authorised people.

**20 — Lifecycle, after 19.** Populate templates/OBLIGATIONS_REGISTER.md from confirmed obligations with party, trigger, evidence, owner, calendar, due window, dependencies, survival, reminders and completion record. Track amendment, renewal, notice, breach, cure, termination, return and exit. Preserve historical versions and explain changed dates. Test leap day, end of month, daylight saving, holiday calendars, notice receipt versus sending, missing trigger and a superseding amendment. Export a reviewable diary with no automatic dispatch.

### E · Formal methods, privacy and delivery

**21 — Lean and executable models, after 02.** Keep core/OPERATING_STANDARD.md LEAN separate from Lean 4. Extend formal/Cap.lean and assurance.py in small paired changes. Each model needs source facts, units, assumptions, excluded cases, reviewer, counterexample and an unresolved outcome for unknown inputs.

| Order | Model and obligation | Boundary test |
|---|---|---|
| a | Prove minimum bounded by claim and cap, identity below cap, monotonicity and idempotence. | Zero, equality, very large integers, incompatible currency and uncertain exception. |
| b | For a fixed aggregate pool prove cumulative payment never exceeds initial capacity and remaining plus paid equals initial capacity. | Two claims exhausting the pool, prior payments, separate baskets and disputed carve-outs. |
| c | Prove closed interval intersection membership iff membership in both. Keep open endpoints and different units explicit. | Touching endpoints, reversed bounds, incompatible units and empty intersection. |
| d | Model approved-version equality and outstanding conditions as preconditions. Prove a changed digest prevents reuse of an earlier approval in the model. | Counterexample to the current simple linear path, waiver expiry and missing evidence. |
| e | Prove offset ordering for explicitly defined integer days. Test actual calendar conversion separately against reviewed fixtures from 20. | Unknown time zone, business-day convention or service rule yields unresolved. |

Run generated boundary vectors through Lean evaluation and Python and compare outputs. Reject proof placeholders and unexpected axioms. Record toolchain and assumptions. Differential testing cannot prove equivalence. Use graph traversal for dependencies and interval arithmetic for simple conflicts. Introduce a solver only with a concrete multi-variable example and a human-readable explanation of inconsistent inputs.

**22 — Private processing, start alongside 01.** Inventory reads, writes, temporary files, logs, model access and retention. Extend exclusive private output and cleanup from pdf_ingest.write_report to HTML and DOCX. Check final permissions, source aliases, partial-write cleanup and no overwrite. Bound total batch bytes, decompression, page pixels, elapsed time and text comparison cost. PDF stream length is currently checked after decoding. Isolate parsing and report resource failures. Examine package relationships, external references, active content and hidden text before opening exports. Test synthetic malformed inputs, interrupted writes, private metadata and a document requesting external disclosure. Keep document text separate from tool instructions. Verify no external calls in offline mode, no cross-matter retrieval and no sensitive text in diagnostics. Document deletion scope and obtain independent review before confidential deployment.

**23 — Repeatable release, after 01 and 10.** Add CI with minimal permissions, synthetic inputs and separate Python, OCR and Lean jobs. Record supported Python versions and tested dependency constraints. Test installation from a clean package, all three manifest versions, skill links, relative paths, example commands and excluded private files. Detect skips, broken links and stale capability counts. Publish a feature-by-host matrix, change log, reproducible demo, known failures and rollback instructions. Keep the existing licence. A missing external result stays unverified.

### F · Quality, verification and product improvements

Added 22 December 2026. These items complement 01–23. They target three outcomes: evidence that current checks work end to end, stronger review output, and safer operation. Every item stays `open` until its acceptance checks have run and the evidence is recorded. Synthetic checks and software tests are not legal approval.

**24 — Quote verifier — locally verified.** Add a checker that confirms each cited quotation (maximum 500 characters) appears in the supplied document text at the cited locator. Support exact and whitespace-normalised matches, and report missing, ambiguous and paraphrased citations separately. Never normalise numbers or negation. Add CLI command `verify-quotes` and tests for changed quotes, repeated quotes and out-of-range locators. This gives the strongest guard against invented citations.

**25 — Cross-reference resolver — locally verified.** Build a clause and schedule reference graph from document text. Resolve references such as `clause 5.2` and `Schedule 2`. Report broken, missing, ambiguous and circular references with source locators. Add CLI command `resolve-references` and tests for resolved references, broken references, cycles and self-references.

**26 — Issue precedence and conflict rules — locally verified.** Define deterministic rules for overlapping findings (for example a liability cap against an indemnity). Produce one primary finding with related findings and a reason. Keep legal rules and seeded knowledge unverified until a qualified reviewer checks them. Add CLI command `resolve-issues` and tests for overlap, ordering and no-overlap cases.

**27 — Ranked fallback positions — locally verified.** Extend the playbook with preferred, acceptable, fallback and walk-away wording for each playbook clause, with a reason and concession sought. Keep commercial preferences separate from legal requirements. Add validation for complete entries and CLI command `fallback-positions`. Start with NDA purpose, exclusions, compelled disclosure, retention and survival.

**28 — Structured memo and redline export — locally verified.** Generate a draft review memo and a clause-by-clause redline table from a matter result, issue register or proposed changes. Support HTML, Markdown, JSON and DOCX (using existing `python-docx` optional support). Keep citation IDs and document locators. Every export carries `human_approval_required: true` and `external_action_authorised: false`. Add CLI command `export-report` and tests for all formats and unchanged source files.

**29 — Confidence and completeness — locally verified.** Add a structural completeness check that reports clause types not found in the supplied documents (for example no governing law, no notices clause, no liability cap), with evidence gaps. Attach explicit confidence levels (`high`, `medium`, `low`, `unverified`) based on evidence status, without claiming legal certainty. Add CLI command `check-completeness` and tests for clean and incomplete sets.

**30 — Multi-document chronology — locally verified.** Build a timeline for bundles with a main contract, amendments, side letters and order forms. Record document dates, apparent version order, clauses overridden by later documents and conflicts where priority is unclear. Unknown dates or priority stay unresolved. Add CLI command `build-chronology` and tests for later amendments, undated documents and unclear priority.

**31 — Stronger evaluation suite — locally verified.** Add mutation checks that alter a quote, date, number or citation in a passing case and confirm the grader fails it. Add adversarial prompt-injection cases covering headers, footnotes, comments, hidden text, track changes and scanned text. Add a noise/OCR variant generator for reflowed text, broken tables and line-break hyphenation. Add a release-only held-out synthetic eval set. Add per-role scoring to the grader and a human-rubric template for a solicitor-reviewed sample. Sync any canonical eval changes to the reference bundle and refresh documented counts.

**32 — Knowledge maintenance and cross-border routing — locally verified.** Extend source watch to write a review note listing changed sources and affected rules and playbook entries; never auto-edit canonical knowledge. Add effective-date and version fields plus validation that a rule is in force on `as_of` when dates are supplied. Add a conflict map for authorities that disagree. Add a cross-border router that flags foreign law, foreign forum and foreign party addresses and emits a specialist-review note. Add tests for changed-source review notes, expired rules, conflicts and foreign-law flags.

**33 — Local review UI — locally verified.** Add a local-only review page that shows each finding beside its quoted clause and draft-only controls (`approve_draft`, `reject`, `needs_more_facts`). It writes a local draft review record and never takes an external action. Bind to localhost and refuse non-local binding by default. Add tests for record creation, rejected inputs and no network or external calls.

**34 — Trace, cost log and provider configuration — locally verified.** Add a JSONL trace log recording role, check, source references, runtime, token counts and estimated cost where supplied. Add a versioned provider configuration schema and offline-default loader. Keep existing live benchmark refusals unless `--approve-live`, model, key and call cap are supplied. Add tests for offline default, invalid config and log content.

**35 — Verification proof jobs and release evidence — locally verified; external gates open.** Ensure CI has separate jobs for Lean 4.19.0 build plus axiom audit, real OCR dependencies (`pdftoppm` and `tesseract`) with OCR tests, clean wheel install and `validate --reference-bundle`, and committed-tree release archive checks. Add local release packaging tests using a temporary Git repository. Live model benchmark runs, Word/LibreOffice interoperability and independent solicitor review remain external gates and must be recorded as unverified until actually run.

### Item 06 verification record · 22 December 2026

- Added `nda-workflow` in `contract_intelligence/nda_workflow.py` and CLI wiring. It connects extraction, quote verification, cross-reference resolution, completeness, chronology, cross-border routing, issue precedence, two-version draft-edit verification, mechanical comparison, memo export, local review payload/preview and handover.
- Extended `examples/nda` with `nda-v1.txt`, `nda-v2.txt`, `schedule-1-notices.txt`, `recipient-brief.json`, `discloser-counterproposal.json` and `workflow-input.json`. The earlier partial trace and extraction files remain as a negative control.
- Clean synthetic run: exit `0`, status `DRAFT_FOR_SOLICITOR_REVIEW`, 3 matched source hashes, 2 exact quote matches, 6 resolved references, 14 clause types found, 2 verified edits, 2 comparison changes, 4 unresolved human decisions and 0 computed blockers. Sources were unchanged, output directory was `0700` with `0600` files, and repeat runs were byte-identical. Missing-schedule and changed-source variants returned exit `1` with `BLOCKED_OR_PROVISIONAL`; existing output and invalid JSON returned exit `2`.
- `tests/test_nda_workflow.py` covers clean, HTML-selected, repeatability, missing-schedule entry/file, changed-source, overwrite, invalid-input and local-review payload cases. `docs/NDA_WORKFLOW.md` records the walkthrough and limits. Software checks and synthetic evaluation remain not legal approval; live model runs, real OCR/PDF packs, Word interoperability and qualified solicitor review remain external gates.

### Follow-up 1 verification record · 31 December 2026

- Added re-review of a new NDA version to `nda-workflow` with `--previous-run PREVIOUS_OUTPUT_DIR` and repeatable `--review-record RECORD.json`. The new baseline document must match the previous run proposed document SHA-256 hash, or the run is blocked with `rereview_lineage_mismatch`.
- The re-review compares clause text and exact quote or linked-change wording presence. Unchanged prior issues and local draft review decisions carry forward as draft-only. Changed or missing clauses and changed evidence reopen the issue and its review decision for fresh human review. Conflicting records for one issue block with `conflicting_review_decisions`. Reusing a prior issue id or supplying a record without a previous run is refused with exit `2`.
- Extended `examples/nda` with `nda-v3.txt`, `recipient-brief-v3.json`, `discloser-counterproposal-v3.json` and `workflow-input-rereview.json`. Clean re-review actual result: exit `0`, `DRAFT_FOR_SOLICITOR_REVIEW`, version 2 baseline matched previous proposed hash, 2 prior issues (`I1` carried forward for unchanged clause 2.1, `I2` reopened for changed clause 5.2), `approve_draft` decision for `I1` carried forward, `needs_more_facts` decision for `I2` reopened, new `I3` issue and `C3` edit verified, 2 unresolved decisions (new `A3` plus reopened `RR-I2`), 0 blockers, unchanged sources and byte-identical repeat runs.
- `rereview.json` records previous-run lineage, per-issue reasons, clause checks, evidence checks and decision status. `issue-register.json`, `unresolved-decisions.json`, `review-payload.json`, `handover.json` and `handover.md` include the carried or reopened state. `tests/test_nda_workflow.py` covers clean carry-forward, lineage mismatch, conflicting records, record without previous run, missing previous folder and reused issue id. `docs/NDA_WORKFLOW.md`, `examples/nda/README.md` and `docs/QUALITY_TOOLS.md` describe the command and limits.
- Re-review remains a deterministic text check. It does not assess legal effect, authenticate decisions or approve wording. Current law, real document packs, Word interoperability and qualified solicitor review remain external gates.

### F verification record · 22 December 2026

- Items 24–34 are implemented and locally tested through new module tests and `tests/test_quality_cli.py`; CLI commands are documented in [QUALITY_TOOLS.md](QUALITY_TOOLS.md).
- Item 31 adds adversarial cases `CI-59` to `CI-64` (public cases now 64) and 5 release-only holdout cases (`HO-01` to `HO-05`). The reference bundle has 31 canonical files (including `provider-config.schema.json`, holdout cases, the human rubric, playbook, fallback positions, authority files and workflows so these commands also work in a clean wheel) and passes `tools/sync_reference_bundle.py --check`.
- Item 35 adds CI jobs for Lean 4.19.0 build plus axiom audit, real OCR dependencies and OCR tests, clean wheel `validate --reference-bundle`, bundle sync and release packaging tests. Local packaging against `HEAD` passed. The CI workflows themselves, local Lean compilation, real OCR binaries, live model runs, Microsoft Word/LibreOffice interoperability and qualified solicitor review remain unverified external gates.
- Review pass on 22 December 2026 fixed clean-wheel CI validation, Python 3.10 `tomllib` support, loopback-origin and session-token checks for the review server, page-aware quote checks, supersedes-aware chronology, prose/heading reference detection, Markdown HTML escaping, consistent CLI outcomes and bundle validation for bundled knowledge files. Regression tests are in `tests/test_review_fixes.py`.
- Update: all seeded authorities, rules, playbook entries, fallback positions, precedence rules and conflict-map entries remain unverified research starting points. Software checks and synthetic evals are not legal approval.

### Release decisions and resumption

- **First build** runs 01, 22, 02–06 and 07 in dependency order. Start 10 and 23 early. Demonstrate that an incomplete NDA stops, a corrected pack can be reviewed and a changed version reopens affected findings.
- **Supervised pilot** requires 08–17 for advertised capabilities, reviewed example outputs, a real host run, application evidence for each claimed document feature and explicit privacy review. Keep unavailable routes disabled or manual.
- **Transaction expansion** adds 18–20 one family at a time. Deliver 21 in parallel with the corresponding executable features. Publish only the scope actually exercised.
- **Resume** by reading the first open item whose dependencies are satisfied. Record a failing example, implement the smallest shared fix, run the positive and negative controls, update the capability matrix and leave an evidence entry. If external grading or access is unavailable, prepare the reproducible fixture and record the missing result. Never generate a passing reviewer record.

## Historical implementation record

The following sections preserve earlier delivery notes and limitations. Use the active backlog above for current sequencing.

## Scope and controls

- Build for supervised legal work; identify the parties, scope, governing law, documents, versions and missing evidence.
- Keep legal requirements distinct from commercial preferences; verify current authoritative sources for the relevant jurisdiction at point of use.
- Use fictional examples and approved precedents only. Keep confidential matter data outside the public repository.
- Preserve the restrictive licence and existing user changes. Do not claim automatic legal approval or execution.

## Phases and current status

1. **Foundation and routing — in progress.** Contract-type routing and evidence requirements added. Claude Code 2.1.78 manifest validation passed with an author-attribution warning. Next: test installed skill discovery in each host and run qualified-user evaluations against complete examples.
2. **NDA, MSA and DPA — initial playbooks added.** Each addresses intake, role-specific issues, evidence, negotiation and handoff. Illustrative NDA, MSA and DPA working drafts, clause patterns and drafting maps are available; none is legally approved. Next: obtain legal review across chosen jurisdictions, complete matter-specific schedules and assess the synthetic benchmarks.
3. **Clause library — initial library added.** Includes risk-allocation prompts, alternatives and illustrative drafting patterns. Next: develop and professionally review fuller drafting examples and playbook-specific fallback matrices.
4. **Word redlining — limited prototype; not complete.** A DOCX tracked-revision generator supports text edits in matching multi-paragraph and table structures, changed run boundaries and unchanged-text formatting, preserves unchanged supported header/footer parts byte-for-byte, and rejects unsupported changes. Tests reconstruct accepted and rejected text and check overwrite/unsupported-content guards. Next: support changed paragraph structure, formatting changes to unchanged text, footnotes, changes to headers and footers, comments, pre-existing changes and content alignment; prove preservation and test opening, accepting and rejecting in actual Microsoft Word. A read-only preflight is available; Word and LibreOffice Writer native comparisons are documented as manual routes. LibreOffice startup encountered a profile lock and its isolated test did not start; no ODT comparison or round trip has been verified. Never silently degrade unsupported documents.
5. **Transaction playbooks — initial guidance added.** SPA, shareholders and loan playbooks, deal workflows and blank closing matrices exist. Next: build full document matrices, CP/closing workflows, specialist decisions and reviewed transaction-specific templates with synthetic cases.
6. **Legal and regulatory modules — initial issue routes added.** Privacy, IP, technology/AI, cross-border and regulated matters require current jurisdiction-specific source checks. A dated source research register is available, not a currency certification. Next: establish a maintenance process and obtain specialist evaluation before relying on legal propositions.
7. **Evaluation and release — in progress.** Fictional scenarios and automated structural tests exist; the scenarios have not been run against a model or assessed by counsel. Next: independently grade substantial synthetic contract sets; run platform installation and Word interoperability checks; add regression tests for all supported document features. A local Word inspection could select a synthetic file but no document window was observed; no Word acceptance/rejection test is claimed.

## Resumption record

- The original plan was published before implementation. Initial playbooks, a clause library, workflows and a bounded Word prototype have been published. A subsequent iteration expands supported matching structures and adds precedent and closing templates.
- Check current `main`, this plan, repository instructions and tests before continuing. Install test dependencies with `python3 -m pip install -r requirements-dev.txt`, then run `python3 -m unittest discover -s tests -v`.
- Prioritise general DOCX redlining and full-transaction evaluations. Do not describe XML reconstruction checks as complete Word interoperability or an automated legal review.
- For every phase, record blockers, tested commands and next actions. Do not mark untested integrations complete.

## Day-by-day implementation sequence

Days are work packages, not calendar dates or an automated schedule. Advance only when the evidence and acceptance checks are recorded. Continue the existing contract, Word and platform phases alongside these packages.

| Day | Work package | Acceptance and current status |
|---|---|---|
| 1 | Map agent roles, evidence handoffs and formal-method boundaries. | Agent protocol and model assumptions documented; implement first examples. |
| 2 | Add a structured evidence-linked handoff record and validator. | Missing evidence, invalid status and unsupported independence are rejected; fixture checks pass. |
| 3 | Build deterministic cap calculation with source, interpretation and human-review fields. | Integer minor-unit cases and invalid inputs tested; no claim of legal correctness. |
| 4 | Add a simple transaction-state model. | Illegal transitions rejected; authority evidence and actual human decisions remain separate from simulation. |
| 5 | Add a narrow Lean proof for the arithmetic model. | Lean 4.36.0 pinned; `lean formal/Cap.lean` passed using the workspace-local official release. |
| 6 | Add constraint and temporal research design and contradictory examples. | Source mappings, assumptions and model limitations reviewed; avoid adding a solver until a justified case exists. |
| 7 | Create independent QA and adversarial scenario fixtures. | Verify missing schedules, conflicts, role errors and unsupported completion; distinguish simulation from independent review. |
| 8 | Test agent loading and handoffs in Codex and Claude. | Record actual version, discovery, prompt, results and failures; no inference from manifest validation alone. |
| 9 | Integrate evaluation with NDA, MSA and DPA examples. | Qualified reviewer grades findings, source citations and false positives; unresolved law marked unverified. |
| 10 | Review gaps, update docs and publish reproducible evidence. | Tests pass, plan statuses are current, and remaining Word/platform/legal-review limitations are explicit. |

### Current delivery record

Days 1–4: initial role handoff documentation, structural checks, fictional cap calculator and a simulated state checker implemented and exercised by automated tests. These checks do not verify the underlying evidence or carry out real agent dispatch. Day 5: the narrow cap theorem passed Lean 4.36.0 in the workspace-local toolchain. This checks the model only; the contract interpretation has not been verified. Day 6: an explicitly modelled integer interval intersection checker and tests are available; no general solver is implemented. Day 7: structural QA checks block recorded missing sources, conflicts and absent independent review; they do not verify that review occurred. Day 9: a 15-case fictional excerpt suite, blind-case output and human-review scoring validation are available across contract types and safety cases; their expected criteria have not been assessed by counsel or tested against a model. Days 7–10: five host-specific agent role definitions and a deterministic planner have been added; independent agent dispatch, adversarial model evaluation, live host discovery and qualified legal review remain pending. Claude CLI has no active login; manifest validation and TOML parsing are not live tests. A fictional read-only Codex CLI test reached the service but the configured model and two alternatives were rejected as unavailable to the signed-in account; no agent ran. The earlier general Word redlining and platform limitations remain open.

## Document intake

A local PDF text-layer extractor records source hash, page locators and empty/failure statuses. An explicit local OCR prototype was tested on a generated image-only page; neither route proves completeness. A bounded manifest-based PDF pack inventory records hashes, page counts and flags while leaving coverage unreviewed. Next: test mixed-layout and diverse scanned documents against originals, reconcile full packs and strengthen real-world privacy controls. The DOCX/ODT redlining, agent-dispatch and platform tests remain separate open items.

## Prioritised delivery programme

This programme extends the earlier phases. A completed file is not evidence that an end-to-end workflow or professional review succeeded.

| Order | Workstream | Deliverables and acceptance evidence | Status |
|---|---|---|---|
| 1 | Document comparison | Investigate a supported Word/LibreOffice backend; preserve original files, cover paragraph, table, formatting, comments, notes and prior revisions; test accept/reject against originals in the target application. Reject or disclose untested features. | Open |
| 2 | Legal evaluation | Blind full-document synthetic benchmarks and role variants; independently graded issue recall, false positives, citations, drafting and missing evidence; version model/host and reviewer. | Open |
| 3 | Agent execution | Host-specific discovery, scoped delegation, source-linked handoffs, independent QA where actually performed, failure and sequential fallback. Run synthetic live tests in each host. | Open |
| 4 | Legal materials | Reviewed, jurisdiction-specific NDA/MSA/DPA and transaction precedents, schedules, negotiation matrices and matter-specific crosswalks. | Open |
| 5 | Document intake | Pack inventory with IDs, versions, hashes, coverage and reviewer; separately approved OCR with per-page status; original-to-issue-to-draft traceability and privacy controls. | Open |
| 6 | Formal models | Source-linked cap, date and conditions models with verified inputs and exceptions; proofs limited to stated assumptions; evaluate against legal interpretation. | Open |
| 7 | Packaging and portfolio | Capability matrix, architecture diagram, fictional end-to-end example, reproducible installation instructions and tested platform versions; preserve licence and honest status. | Open |
| 8 | Security and release | Independent privacy/security review, dependency hygiene, resource limits, confidential-storage and retention checks; no production claim until the above gates are met. | Open |

### Verification gates

- A structural unit test does not certify legal correctness, an actual agent run or Word interoperability.
- Preserve all source documents; compare output with the original and revised versions and record unsupported features.
- Do not infer legal approval, execution, OCR accuracy or reviewer independence from a status field.
- Record each delivered change, the test command, observed result, unresolved limitations and next action in this plan.

### Current implementation increment

Added an explicit local Tesseract/Poppler OCR prototype with caller-selected page ranges and private scratch storage; a synthetic image-page and CLI test passed. Added a structural source-to-issue/change/decision reference checker, three longer fictional evaluation exercises, and a status-labelled capability matrix and fictional trace. Both require further real-world, security and professional evaluation. General Word comparison, live agent dispatch, independent legal grading and host interoperability remain open.

### Latest increment

A manifest-based PDF pack inventory now detects missing, duplicate and mismatched listed files, and the bounded DOCX generator preserves unchanged, supported header/footer parts byte-for-byte. Synthetic tests exercise the CLI, private output, overwrite refusal and header/footer preservation. Changed headers and footers, general Word interoperability, live agent execution, independent legal grading and full pack coverage remain open.

## Priorities for the next implementation cycle

These items build on the delivery programme above; they are work to be evidenced, not completed features.

1. **Document comparison:** expand supported Word structures and preserve notes, comments, numbering and existing revisions only where behaviour is verified. Test accepting and rejecting changes in Microsoft Word and separately test the LibreOffice/ODT route. Keep fail-closed behaviour for unsupported content.
2. **End-to-end NDA workflow:** connect PDF pack inventory and page extraction to evidence-linked issues, proposed drafting, comparison, decisions and handover. Detect missing documents and uncertainty. Begin with a fictional, reproducible example; do not imply automated legal analysis or verified source authenticity.
3. **Independent evaluation:** build complete fictional NDA, MSA and DPA cases with role variants and blind assessment of issue recall, false positives, citations and drafting. Record model, host, reviewer, unresolved uncertainty and actual results; obtain qualified independent review.
4. **Live agent testing:** verify host discovery, scoped delegation, source-linked handoffs, failures and sequential fallback in supported platforms. Document actual runs and distinguish role definitions from independent review.
5. **Legal materials:** develop and obtain jurisdiction-specific professional review of NDA, MSA and DPA precedents and fallbacks; extend transaction workflows and completion documents after those foundations.
6. **Security and privacy:** test adversarial instructions in source documents, least-privilege agent access, untrusted-file handling, private storage, retention and deletion; seek independent security review.
7. **Portfolio demonstration:** publish a fictional, reproducible NDA or MSA walkthrough with source, issue register, negotiation positions, comparison, decision handoff, test results and explicit limitations.
8. **Formal methods:** extend Lean or other models only for identified calculations or states; record assumptions and test model inputs independently. Proof does not establish contract interpretation.

Start with comparison and the NDA workflow, then independent evaluation and live agent testing. Advance each item only on observed evidence; maintain existing legal, platform and privacy limitations.

### Evidence-link increment

Added a quotation-to-extracted-page consistency check using existing source, issue, change and decision records, and a fictional partial NDA walkthrough. A generated synthetic PDF extraction is exercised in tests. The checker compares supplied metadata and text; it does not reopen or authenticate the source and is not an automated legal review. Actual full-document NDA review, agent execution, drafting integration, Word interoperability and independent legal evaluation remain open.

### Work 01 progress

Added strict outcomes for reported QA, trace, evaluation, pack and extraction flags. Existing evidence-check behaviour is retained. Regression run: `python3 -m unittest discover -s tests -q` passed 44 tests, including blocked and clean trace checks, invalid inputs and retained inventory output. Additional acceptance cases for evaluation, OCR and PDF strict outcomes remain open. Next: complete those tests before marking 01 locally verified, then proceed to 02 and 22.

### Work 01 and 02 verification

Strict-mode tests now include incomplete and complete evaluations, mixed blank/text PDF extraction and a blank-page OCR run. `python3 -m unittest discover -s tests -q` passed 49 tests on this machine. Work 01 remains open for a complete command-by-command acceptance matrix and centralised outcome handling. Work 02 has an initial versioned inventory validator for expected and received documents, but adapters, issue dispositions, authority and migration are still outstanding.

### Coverage check increment

The evidence checker now reports missing or mismatched extraction and missing or unreviewable pages for every listed document, even with no issues. A matching extraction remains unverified. This addresses one failure from item 04; complete source reconciliation and the rest of item 04 remain open.

### Citation ambiguity increment

Evidence checks flag repeated exact quotations as ambiguous and reject out-of-range extraction pages. These checks do not establish source authenticity or legal review. Items 03 and 04 remain open for original-file reconciliation, OCR provenance and the remaining acceptance cases.

### Evidence isolation increment

Evidence checks reject extraction reports whose document IDs do not appear in the matter, reducing accidental cross-matter mixing. The IDs and report content remain user supplied and unverified.

### Source reconciliation increment

Added a combined pack inventory and PDF extraction command. It checks the extracted byte digest and page count against the inventory and suppresses extraction results if they differ. The inventory and extraction are separate reads, not a single atomic snapshot. Synthetic mixed-page and changed-digest tests pass. OCR batch reconciliation, filesystem race hardening and full acceptance criteria for item 03 remain open.

### Snapshot reconciliation increment

Pack inventory and extraction now use the same bounded per-document byte snapshot. A test changes the source after the snapshot and confirms both results refer to the original bytes. Filesystem race hardening and OCR batch reconciliation remain open.

### OCR batch reconciliation increment

Added a private report that compares multiple OCR batches against a text extraction, rejects stale hashes and incomplete batch ranges, preserves separate readings and flags conflicts. Missing extraction pages remain visible. Every page remains subject to review; source identity is based on supplied metadata. Human corrections, original-file revalidation and full item 03 acceptance remain open.

### Original-file revalidation increment

Added a revalidation command comparing current files with prior supplied inventory hashes, versions, paths and page counts. Synthetic tests cover unchanged, changed, missing and reidentified files. Matching bytes do not establish authenticity. OCR corrections and full item 03 acceptance remain open.

### Matter current-version increment

The matter inventory now requires an explicit current version for received documents, retains older versions and reports coverage for the current version. A reviewed version requires a reviewer and evidence reference. Added a fictional CLI example and regression tests. Existing legacy records require an explicit adapter, which remains open under item 02. The validator does not authenticate reviewer or evidence.

### Trace adapter increment

Added a private round-trip adapter from legacy trace records to a versioned inventory. It retains the full original trace and refuses reverse conversion if mapped source identity, current version, coverage or evidence changed. Owner must be explicitly supplied. Other legacy formats and shared issue and authority models remain open.

### Decision-history increment

Added a separate structural decision-history checker for source-version and scope changes, explicit supersession, conflicting active decisions, rejection, withdrawal, risk acceptance and claimed incorporation. Tests cover rejected wording, valid no-change outcomes and changed-source reopening. It does not inspect draft text or authenticate decisions. Integration with shared matter records and full item 05 acceptance remain open.

### Matter decision linkage increment

Added a structural check joining decisions to matter IDs, issue and document IDs, current versions, source hashes and coverage. Tests cover stale source versions, cross-matter records and unknown issues. Source and draft bytes, authority, actual incorporation and full item 05 acceptance remain unverified.

### Text snapshot decision check

Added an exact UTF-8 source and target snapshot check for recorded changes, including source and target hashes, approval target hash, missing or repeated text and claimed incorporation. This does not establish clause context, detect unrelated edits, read Word or authenticate approval. Full item 05 remains open.

### Word output integrity increment

Word output is now created exclusively with owner-only permissions, and partial files are removed after a write failure. A synthetic write-failure test checks cleanup and source retention. General Word interoperability and items 07–09 remain open.

### Word reconstruction increment

Added an independent paragraph-by-paragraph reconstruction fixture with repeated clauses, Unicode and a table. It verifies untouched package parts and demonstrates that removing an insertion makes the accepted result differ. Numbering, application interoperability and the rest of item 07 remain open.

### Word alignment and resource increment

The bounded comparator now rejects exact unique paragraphs found at different positions and enforces a total comparison-work limit before writing. Tests cover a moved pair and aggregate work across multiple paragraphs. Edited moves, repeated paragraphs and general alignment remain unverified and require manual review.

### Legacy evaluation adapter increment

Added an adapter for the three legacy excerpt cases with explicit caller-supplied criticality for every issue. It preserves legacy IDs and missing-document notes and does not expose criteria in blind-case output. These overlapping fixtures are not independent benchmark cases. Legal review, globally unique suite validation and the remaining item 10 criteria remain open.

### Evaluation inventory increment

Added cross-suite case and suite ID validation, existing locator validation and exact excerpt overlap reporting. The existing two rubric suites contain 18 cases, 59 criteria and 29 critical criteria. Exact matching does not detect paraphrased overlap or establish independence. Legal review, richer criterion metadata and the remaining item 10 checks remain open.

### Blind case export increment

Added a private single-case export with canonical suite and case hashes. Reference criterion fields are excluded, but the export does not isolate the model or remove details already present in case scope and source text. Response capture, grading, private holdouts and actual blind runs remain open under item 11.

### Evaluation response capture increment

Added response capture and offline verification of suite, case and response hashes, with explicit completed, failed or interrupted run status and supplied model metadata. Synthetic tests detect changed responses, suites and blind cases. Prompt bytes, model execution, isolation, grading and reviewer identity remain unverified. Item 11 remains open.

### Evaluation run summary increment

Added planned-case aggregation with explicit missing and incomplete denominators, ungraded critical criteria, critical concerns and complete-group macro rubric scores by contract type and role. Scores use supplied judgments and do not measure issue precision or recall. Live runs, adjudication and the rest of item 11 remain open.

### Adjudicated issue scoring increment

Added issue-level precision, recall, explicit false positives, missed critical issues and duplicate finding reporting from caller-supplied adjudications. Incomplete reviews suppress final metrics and missed-issue claims. Tests cover duplicates, zero denominators and a critical miss. Citation metrics, multi-reviewer adjudication, live model runs and the rest of item 11 remain open.

### Citation and reviewer comparison increment

Added summaries of supplied citation assessments and comparisons of two rubric reviewers for the same response. Incomplete assessments suppress citation rates, and disagreements or missing criteria require adjudication. Reviewer independence and legal correctness remain unverified. Live evaluation and remaining item 11 requirements are open.

### Cap proof increment

Lean 4.36.0 compiled additional claim-bound, below-cap identity, idempotence and claim-monotonicity theorems. Three boundary evaluations matched the Python cap calculator. `#print axioms` reported `propext` where used and no `sorryAx`. Aggregate pools, intervals, approval states, calendar models and legal interpretation remain open under item 21.
