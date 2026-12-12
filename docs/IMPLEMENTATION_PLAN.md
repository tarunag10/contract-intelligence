# Contract Intelligence implementation plan

This plan tracks the work needed to extend the contract toolkit. Update statuses and evidence as work proceeds; a capability is not complete merely because a file exists.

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
