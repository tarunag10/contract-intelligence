# Workflow router

Start with intake. Do not choose a clause playbook until the contract type, parties, jurisdiction, governing law, execution status and date are known.

1. Read `core/OPERATING_STANDARD.md`, `core/EVIDENCE_AND_RISK.md` and this router.
2. Run stage S01 and S02. Record reviewer, role, jurisdiction, governing law, contract type, parties, execution status, transaction date and the actual question.
3. Pick a profile in `profiles.json` if one fits. Always follow its normal route; add the material exception check it names.
4. Open only relevant practice modules, playbooks and registries.
5. Keep risk labels (R0-R4) separate from readiness (`DRAFT_FOR_PROFESSIONAL_REVIEW` or `BLOCKED_OR_PROVISIONAL`).
6. End with a status block: verified facts; open issues; red blockers; decisions needed; next actions, owner and real deadline; documents and sources checked.

## Scope to agent route

- Ingestion only -> `ingestion`.
- Clause analysis -> `clauses`.
- Risk, liability and remedies -> `risk`.
- Negotiation, redlines and fallback wording -> `negotiation`.
- Obligations, notices, termination and force majeure -> `obligations`.
- Data, sanctions, anti-bribery, competition and consumer -> `compliance`.
- Disputes, governing law, jurisdiction and limitation -> `disputes`.
- Full matter review -> `full` or `review`.

The legal-research role receives no matter documents and no prior handoffs. Any cross-border, foreign governing law, foreign jurisdiction or foreign mandatory rule is flagged for specialist review.

## Boundaries

Never execute, amend, sign, seal, vary, novate, assign, terminate, forfeit, serve, admit, waive, settle, approve payment, release security, file or send correspondence. A clean finding list is never authority to act.
