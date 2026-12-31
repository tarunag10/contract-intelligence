# Changelog

## Unreleased

Added NDA re-review follow-up: `nda-workflow --previous-run` re-reviews a new contract version against an earlier output folder, checks baseline-to-previous-proposed hash lineage, carries forward unchanged issues and local draft review decisions, reopens changed clauses and evidence, and writes `rereview.json`. Conflicting review records and lineage mismatches block; carried-forward decisions remain draft-only. Added synthetic version 3 fixture and tests.

Hardened the offline CLI: `--version` now reports the package version; `schema-check` validates a record against a bundled JSON schema with no third-party dependency; `deterministic-eval` runs 18 golden offline cases for the bounded calculators, dates and review scaffold. Out-of-range cap, interest and date inputs now return actionable errors instead of decimal or calendar tracebacks. `workbench set-status` requires exactly one target and a status from the correct family; `export-actions` prefixes spreadsheet formula characters. The bundled `eval-case.schema.json` now matches the shipped evaluation cases (they previously failed validation), and repository hygiene adds dependabot, issue and pull-request templates, a code of conduct and `.editorconfig`.

Added plan item 06: one-command fictional NDA proof of work (`nda-workflow`) that connects the complete synthetic NDA bundle, extraction, deterministic checks, cited issue register, verified draft edits, comparison, draft export, local review payload/preview and handover in a new private output directory. The earlier partial NDA files remain as a negative control. All supplied analysis stays separate from computed checks; no source file is modified and no external action is authorised.

Added plan items 24–35: quote verification, cross-reference resolution, issue precedence, completeness checks, multi-document chronology, ranked fallback positions, draft memo and redline export (md/html/json/docx), a local-only draft review page, trace and cost logging, provider configuration, mutation checks, noise variants, a release-only holdout set, per-role scoring, adversarial prompt-injection cases, source review notes, rule-date currentness, an authority conflict map, cross-border routing and stronger CI verification. The tool now has 64 public eval cases, 5 holdout cases, 8 schemas and 31 synced reference files (including playbook, fallback positions, authority files and workflows so the clean wheel can run these commands). Live model runs, Lean and OCR CI execution, Word interoperability and qualified solicitor review remain external gates.

Added a supplied-quotation to extracted-page consistency check and a fictional partial NDA walkthrough. Source authentication and legal review remain separate.

Added bounded PDF pack inventory and preservation of unchanged DOCX headers and footers; both remain subject to the documented limitations.

Added explicit bounded local OCR for selected PDF pages and a structural source-to-decision reference checker. OCR output and user-entered decisions remain unverified.

Added 15 fictional evaluation scenarios, blind-case extraction, a human-review rubric and scoring-record validation. No model performance or independent legal review is claimed.

Added optional local PDF text-layer extraction with page locators, source hashing, review flags and synthetic tests. OCR and full document-pack processing remain separate.

Documented LibreOffice Writer comparison as a manual alternative, with its conversion limitations and unverified local test status.

Added non-writing Word preflight, Microsoft Word comparison guidance and live platform test outcomes. General automated Word redlining and live agent dispatch remain unverified.

Added host-specific agent definitions and a deterministic planner. Expanded bounded Word text comparison to different run boundaries while preserving run styles; general Word comparison and live agent testing remain open.

Added illustrative MSA and DPA working drafts, a dated research source index, fictional evaluation cases, modelled-interval checks and a structural QA blocker check. No legal or independent-review certification is implied.

Added a daily implementation sequence, evidence-linked handoff protocol, narrow cap and transaction-state prototypes, synthetic examples and a Lean 4.36.0-checked proof pilot. No live agent dispatch or legal verification is claimed.

## 0.3.0

Expanded conservative Word tracked revisions to matching multi-paragraph and table structures, added illustrative contract drafting patterns and transaction working matrices, and recorded Claude manifest validation. General Word comparison and interoperability testing remain outstanding.

## 0.2.0

Expanded the instruction set into contract-specific workflows, specialist skills, evidence and LEAN rules, supervised handoffs, blank templates, fictional examples and offline structural validation and text comparison. Added portable manifest. No external signing, native Word redlining or legal-source verification service is included.

## 0.1.0

Initial contract review instructions and fictional example.

## 1.0.0 — 2026-12-20

- Added canonical `SKILL.md`, core source policy, host adapters and setup skill.
- Added versioned knowledge base: seeded authorities and rules, clause playbook, issue catalogue, 15 stages, 16 profiles, practice modules, 10 role prompts, 29 templates and 7 schemas.
- Added supervised ten-role team protocol and validator (`contract_intelligence.team`).
- Added deterministic CLI (`contract-intel`): validate, workflow, review, deadline, liability-cap, interest, compare-documents, extract, to-docx, fill-docx, source-watch, workbench and export-actions.
- Added 58 fictional evaluation cases with 6 positive controls, structural grader and paired benchmark harness.
- Added Lean 4.19.0 `ContractReview` Lake project, candidate rule mappings, Python bridge and formalisation tests.
- Added CI workflows, release tooling, documentation and a fictional worked example.
- All seeded authorities and rules remain unverified research starting points; no live-model, host-UI, current-law or lawyer-review result is claimed.
