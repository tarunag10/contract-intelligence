# Contract Intelligence implementation plan

This plan tracks the work needed to extend the contract toolkit. Update the status and evidence after each phase; a capability is not complete merely because a file exists.

## Scope and controls

- Build for supervised legal work; identify the parties, scope, governing law, documents, versions and missing evidence.
- Keep legal requirements distinct from commercial preferences; verify current authoritative sources for the relevant jurisdiction at point of use.
- Use fictional examples and approved precedents only. Keep confidential matter data outside the public repository.
- Preserve the restrictive licence and existing user changes. Do not claim automatic legal approval or execution.

## Phases

1. **Foundation and routing** — contract-type intake, source and issue records, skill routing, clear output formats and evaluation design. Acceptance: links resolve; missing evidence and jurisdiction remain explicit. Status: pending.
2. **NDA, MSA and DPA** — role-aware playbooks, checklists, positions, fallbacks and fictional evaluations. Acceptance: each identifies inputs, dependencies, evidence, escalation and deliverables. Status: pending.
3. **Clause library** — liability, indemnities, confidentiality, IP, termination and core boilerplate with balanced alternatives and explicit assumptions. Acceptance: examples are labelled illustrative and tied to drafting instructions and related clauses. Status: pending.
4. **Word redlining** — native tracked-change output and comparison support, preserving supported document features and rejecting unsupported content rather than silently losing it. Acceptance: end-to-end fixtures prove accepted/rejected content, revisions, unchanged originals and error handling; identify remaining Word compatibility limits. Status: pending.
5. **Transaction playbooks** — share purchase, shareholders and lending, with ancillary documents, approvals, signing/completion and post-closing controls. Acceptance: role-specific deal documents, decision points and handoffs. Status: pending.
6. **Legal and regulatory modules** — technology/AI, IP licensing, privacy and cross-border issues; maintain a source register without claiming legal currency. Acceptance: source verification and escalation requirements are explicit. Status: pending.
7. **Evaluation and release** — meaningful tests, synthetic cases, documentation, packaging checks, and a verified repository update. Acceptance: report commands, observed results and host/Word testing that has not been done. Status: pending.

## Resumption record

- Starting point: repository main `df2e2268b7175c15174639b5b93cf18613c19ee5`.
- Resume by checking the current main branch, this plan, relevant files and test results before changing anything.
- For every incomplete phase, record exact blockers, tests run and next action. Do not label untested integration complete.
