# Contract Intelligence implementation plan

This plan tracks the work needed to extend the contract toolkit. Update statuses and evidence as work proceeds; a capability is not complete merely because a file exists.

## Scope and controls

- Build for supervised legal work; identify the parties, scope, governing law, documents, versions and missing evidence.
- Keep legal requirements distinct from commercial preferences; verify current authoritative sources for the relevant jurisdiction at point of use.
- Use fictional examples and approved precedents only. Keep confidential matter data outside the public repository.
- Preserve the restrictive licence and existing user changes. Do not claim automatic legal approval or execution.

## Phases and current status

1. **Foundation and routing — in progress.** Contract-type routing and evidence requirements added. Claude Code 2.1.78 manifest validation passed with an author-attribution warning. Next: test installed skill discovery in each host and run qualified-user evaluations against complete examples.
2. **NDA, MSA and DPA — initial playbooks added.** Each addresses intake, role-specific issues, evidence, negotiation and handoff. Illustrative NDA working draft, clause patterns and MSA/DPA drafting maps are available. Next: add complete approved MSA/DPA precedents, more examples, evaluation benchmarks and legal review across chosen jurisdictions.
3. **Clause library — initial library added.** Includes risk-allocation prompts, alternatives and illustrative drafting patterns. Next: develop and professionally review fuller drafting examples and playbook-specific fallback matrices.
4. **Word redlining — limited prototype; not complete.** A DOCX tracked-revision generator supports text edits in matching multi-paragraph structures, matching tables and unchanged run formatting, and rejects unsupported changes. Tests reconstruct accepted and rejected text and check overwrite/unsupported-content guards. Next: support changed paragraph/run structure, formatting changes, footnotes, headers, comments, pre-existing changes and content alignment; prove preservation and test opening, accepting and rejecting in actual Microsoft Word. Never silently degrade unsupported documents.
5. **Transaction playbooks — initial guidance added.** SPA, shareholders and loan playbooks, deal workflows and blank closing matrices exist. Next: build full document matrices, CP/closing workflows, specialist decisions and reviewed transaction-specific templates with synthetic cases.
6. **Legal and regulatory modules — initial issue routes added.** Privacy, IP, technology/AI, cross-border and regulated matters require current jurisdiction-specific source checks. Next: add maintained, dated source records and specialist evaluation before relying on legal propositions.
7. **Evaluation and release — in progress.** Fictional scenarios and automated structural tests exist; the scenarios have not been run against a model or assessed by counsel. Next: independently grade substantial synthetic contract sets; run platform installation and Word interoperability checks; add regression tests for all supported document features. An attempted local Word inspection timed out; no Word acceptance/rejection test is claimed.

## Resumption record

- The original plan was published before implementation. Initial playbooks, a clause library, workflows and a bounded Word prototype have been published. A subsequent iteration expands supported matching structures and adds precedent and closing templates.
- Check current `main`, this plan, repository instructions and tests before continuing. Install test dependencies with `python3 -m pip install -r requirements-dev.txt`, then run `python3 -m unittest discover -s tests -v`.
- Prioritise general DOCX redlining and full-transaction evaluations. Do not describe XML reconstruction checks as complete Word interoperability or an automated legal review.
- For every phase, record blockers, tested commands and next actions. Do not mark untested integrations complete.
