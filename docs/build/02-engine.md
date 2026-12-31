# Engine contract · B01–B10 and B12

[Queue](01-queue.md) · [Forms](03-forms.md) · [Fixtures](04-matters.md)

## Compatible readers first

Use existing matter.py, assurance.py, reconcile.py, decisions.py, traceability.py and workbench.py. Inventory required fields and consumers in both Python entry points. Add new schema versions beside old ones. Read legacy input into a new immutable snapshot with source version, original fields, migration version and warnings. Validate before switching a writer. Prove old export reimports losslessly or refuse an unsafe downgrade. Never overwrite originals. Legacy report-only commands retain defaults. Strict automation should return 0 for satisfied structural checks, 1 for findings with a diagnostic report, 2 for malformed input or tool failure. Test clean, blocked and malformed through CLI and API.

Make core/EVIDENCE_AND_RISK.md the semantic authority. core/RISK_AND_EVIDENCE.md becomes a compatibility guide. Root SKILL.md owns routing. Generate or link the nested entry with paths valid from its installed location. Check AGENTS.md, CLAUDE.md, GEMINI.md, specialist skills and knowledge/workflows/ROUTER.md for stale definitions. Test a clean installed host without the repository root. Missing canonical material must produce an incomplete-install message.

| Legacy | Normalised behaviour |
|---|---|
| Low, Moderate, High | R1, R2, R3. Preserve rationale, affected party and unresolved blockers separately. |
| Informational, explicit blocking | R0 only on supported facts. Use R4 for justified critical or blocking grounds. No inferred clearance. |
| NOT PROVIDED, UNREADABLE | missing with distinct reason and attempted source |
| ASSERTED, CONFLICTING | asserted, conflicting respectively |
| DOCUMENTED, CORROBORATED | unverified until relevant evidence check passes. Preserve corroboration separately. |
| DRAFT_FOR_PROFESSIONAL_REVIEW | accept alias for DRAFT_FOR_SOLICITOR_REVIEW in E&W mode. Preserve original for legacy export and localise display outside E&W. |
| BLOCKED_OR_PROVISIONAL, unknown | preserve blocked status. Unknown values produce a diagnostic and prevent reliance. |

Keep readiness, evidence, risk, lifecycle and human authority distinct. A review decision does not establish a contractual fact. Never convert a draft disposition into approval to perform an external act.

## Response policy

Create core/COUNSEL_OUTPUT_STANDARD.md. Connect knowledge/practice/REVIEW_AND_DRAFTING.md and NEGOTIATION.md through NEGOTIATION_AND_DRAFTING.md. Update skills/contract-review, contract-drafting, contract-negotiation and contract-redlining SKILL.md files and knowledge/agents/prompts/negotiation-drafting.md. Keep the structured handoff and render usable prose from the same record.

1. Classify requested output, represented party, objective, risk mandate, supplied deal facts, version, scope, jurisdiction and date. Ask only material unresolved questions. If safe to proceed, state conditional assumptions. Unknown role means show both perspectives or request direction.
2. For full review give a concise executive recommendation, key terms table, priority issues with clause and quote, practical impact and legal uncertainty before recommendations, operative amendments, negotiating order and exchanges, outstanding approvals and coverage. Distinguish blockers from points that can be conceded. Include sound provisions in coverage without manufacturing issues.
3. For a limited rewrite return only requested operative language and any requested brief explanation. Put caveats, provenance, unresolved variables and status in a separate handover. Never place review labels or private reserves in the agreement. Preserve defined terms, numbering, spelling conventions and house style. Default commentary to concise professional British English. Give plain English on request.
4. For comparison distinguish added, deleted, moved, unchanged and unresolved text. Explain change in allocation, who gains, cumulative effect and whether previous proposals survived. A later filename or modified date cannot determine the governing version.
5. For negotiation distinguish opening request, acceptable outcome, fallback and escalate/decline threshold. State why, proposed wording, give/get exchange, who must decide and which facts reverse the recommendation. No invented market norms, client mandates or authorities.

## Data contracts

Extend equivalent existing schemas first. Proposed additions under schemas/ are clause-coverage.schema.json, review-findings.schema.json, proposed-amendments.schema.json and negotiation-position.schema.json. Use strict types, required keys, enums, bounded strings and arrays, unique IDs, no duplicate JSON keys or unknown operational fields, no non-finite numbers. Use decimal strings plus currency or integer minor units with scale, ISO dates and explicit time zone for instants. Persist content hashes alongside IDs in the owning snapshot. Reject dangling references and different-matter joins.

| Record | Required information and invariant |
|---|---|
| Matter | ID, schema, revision, scope, parties/capacities, objectives, authority limits, law/forum/seat, as-of, document manifest, profile and gaps. Blank is unknown. |
| Source | ID, original SHA-256, parent version, media type, execution evidence, page count if available, extractor/version, snapshot hash, limitations. Rehash before reliance. |
| Unit | Source/version, stable structural path and ordinal, page or paragraph/table coordinates, offsets, text hash, extraction method, scope and review outcome. A repeated heading is not an ID. |
| Finding | ID, issue key, affected party, unit references, exact quote, evidence label, priority and reasons, competing readings, consequence, linked rule IDs, next decision and related findings. |
| Patch | ID, issue ID, source hash, base revision, operation, target path, exact preimage and offsets, replacement, permitted scope, dependencies, rationale and draft decision references. |
| Decision | ID, prior decision ID, actor and capacity, time, issue/patch ID, source and proposal hashes, outcome, limitation and evidence. Append only. |
| Run | ID, input manifest hash, knowledge and adapter versions, mode, checks, skipped checks, warnings, output hashes, readiness and trace. Keep sensitive detail private. |

### Processing sequence

1. Inventory expected and received attachments. Validate type, size, expansion, permissions and paths. Preserve original bytes. Keep OCR candidates distinct, including source_page_count and ocr_text_unverified when adapting legacy inputs. Never fabricate page numbers for reflowable Word documents.
2. Segment headings, recitals, clauses, schedules, annexes, tables, signature blocks and incorporated material. Keep headers/comments and instructions untrusted. Reconcile every source page and unit with one of reviewed-clear, reviewed-issue, missing, unreadable, pending or excluded-with-reason. Track partial units separately. Report reviewed/expected and unknown denominator explicitly. Empty, skipped or unbounded evidence never implies complete coverage.
3. Resolve exact quotes of at most 500 characters at the supplied location. For allowed whitespace normalisation retain an offset mapping to original text. If multiple hits remain, ask for a narrower locator. A document-only locator supports presence or gap only. Re-extract or flag mismatches.
4. Build typed edges defines, uses, incorporates, amends, overrides, exception-to and depends-on. Index scoped definitions separately. Detect orphan uses, conflicting definitions, cycles and absent schedules. For example, a credit described as the sole remedy affects termination rights. Show both sources. Do not collapse conflicting readings into one unsupported answer.
5. Keep existing 15 stage IDs stable. Map knowledge/playbooks/NDA.md, MSA.md, SPA.md, SHAREHOLDERS.md and LOAN.md to new distinct P-NDA, P-MSA, P-SPA, P-SHAREHOLDERS and P-LOAN after duplicate checks. Map DPA.md to P-DATA where appropriate. Each profile needs triggers, exclusions, roles, normal_route referencing real stages, material_exception, authority references, required annexes and fixtures. Route procurement, outsourcing, JV, licensing and finance next. Test employment separately from P-CONSULTANCY.
6. Compile precedents in stable dependency order. Type-check questions, select applicable variants, resolve repeated variables once, generate numbering and references after inclusion, lint defined terms, precedence and missing schedules. Allow visible placeholders in working drafts only. Block clean export on missing essential input or unresolved token. Keep valid provisional analysis available.
7. Separate supplied analysis, deterministic observations and model proposals. Default to offline supplied inputs. Model adapters receive minimum authorised evidence and return validated data only. Enforce bounds, timeouts, explicit budget, no document-directed tool use and no silent provider fallback. A supervised run records intake, specialist findings, reconciliation, proposed draft and independent QA in order. A different role label alone proves no independence. A model cannot write a trusted decision or set readiness.
8. Recheck source and scope before applying edits to a copy. Reject ambiguous anchors, overlapping ranges, unlinked changes, stale revisions or a rejected patch. Apply disjoint edits from high to low offsets per unit, recompute delta and revalidate definitions and references. Record dependent concerns outside the authorised scope without editing them. Invalidate affected decisions after source, proposal or rule changes.
9. Keep v1 fallback fields unchanged for old consumers. Update fallback_positions.py strict allowlist and schema version selection before emitting v2. Link role-specific entries by clause_id, role, profile and version. Preserve preferred, acceptable, fallback, walk_away, rationale, concession_sought and review_status. Add objectives, operative samples, conditions, dependency IDs, facts changing advice, risk and authority requirements. Unknown role must not silently select the first row. All flags remain draft-only.
10. Produce the same validated record through CLI, app and host adapters. Compare logical JSON after excluding declared volatile metadata. Return unsupported features explicitly and never silently downgrade native revisions to a table.
