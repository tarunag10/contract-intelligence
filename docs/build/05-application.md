# Standalone application, private deployment and lifecycle

[Queue](01-queue.md) · [Worked fixture](04-matters.md) · [Assurance](07-assurance.md)

## B13 · One engine, optional interfaces

Proposed stack: Python services shared with the CLI, FastAPI, SQLite for local use, React and TypeScript with locally bundled assets. Add optional app dependencies in pyproject.toml and lock frontend dependencies. Preserve dependency-light CLI installation. Keep review-ui usable as a lightweight local preview. Do not fork the analysis logic in JavaScript. No plugin, cloud account or paid provider required to open the app or replay M01. Generative drafting requires a configured model or supplied proposals. Deterministic mode can assemble approved templates from inputs.

Target files under app/server/:

- main.py and settings.py — app factory, explicit data root, local session bootstrap, capabilities and shutdown.
- storage.py and migrations/ — transaction interface, SQLite implementation, schema versions, integrity checks and reversible migration drills.
- routes/ — typed inputs, object authorisation, revision preconditions, validation errors, no tool dispatch from document content.
- jobs.py — bounded extraction and rendering queue, cancellation, immutable result snapshots, resumable jobs and cleanup.
- exports.py — private staging, content checks, atomic publication to a new directory and export manifest. Never directly expose filesystem paths.
- tests/ — API contract, migration, restart, concurrency, rollback, privacy, quota and no-egress tests. Include in CI discovery.

Use a private data root outside the clone. Separate logically isolated workspaces, matter directories and database rows. Store originals by opaque ID with hashes and original labels as metadata. Record workspace, matter and revision on documents, units, findings, proposals, decisions, jobs, exports, obligations and events. Use scoped foreign keys and transactions. No global deduplication across tenants. A new revision points to a parent. A decision binds to the exact snapshot. Derive audit history from append-only events with actor, timestamp, action, object and hash, avoiding contract text in logs. Preserve retention limits and authorised deletion. Document backup expiry and holds.

### API contract to implement

All paths relative to /api/v1. M denotes /matters/{matter_id}. Use typed JSON and multipart uploads, no filesystem path from clients. Return request ID, schema version, matter revision and warnings. Every resource read rechecks scope. Use revision preconditions for writes and idempotency keys for retryable jobs. A reused key with different input is a conflict.

| Method and path | Input → result | Required negative test |
|---|---|---|
| GET /capabilities | versions, supported modes and formats, verified modules and limitations | no secrets or absolute paths |
| POST /matters | role, objective, scope, dates and profile → ID and revision | unknown role may remain unresolved, never guessed |
| POST M/documents | file, type and parent ID → immutable document and inventory job | reject oversize, path traversal, mismatched signature |
| POST M/assemble | form version and answers → working draft, unset fields, dependencies | unsupported combination cannot become clean |
| POST M/reviews | scope, snapshot, supplied or explicitly authorised mode → job | no silent remote calls |
| GET M/jobs/{id} | status, progress, warnings and result IDs | another matter's ID gives no disclosure |
| POST M/jobs/{id}/cancel | request cancellation → terminal state after cleanup | no partial export |
| GET M/coverage and GET M/findings | paged units and linked issues | missing pages remain visible |
| POST M/compare | two version IDs → deltas and unsupported structures | unrelated source pair requires explicit pairing |
| POST M/proposals | validated edit to current version → preview | stale or overlapping edits rejected |
| POST M/decisions | proposal hash, disposition and reason → append event | no automatic agreement, no cross-version reuse |
| POST M/exports | selected artifacts, audience and revision → preview manifest | private sentinel blocks external pack |
| GET M/exports/{id} | authorised attachment stream | reject expired or revoked session |
| GET M/obligations | effective snapshot, as-of date → source-linked candidates | unconfirmed execution stays provisional |
| DELETE M | explicit local confirmation and revision → retention-aware deletion result | preserve holds and disclose residual backups |

Use 201 for created records, 202 for jobs, 409 for stale/conflicting revisions, 413 for size, 415 for media and 422 for invalid fields. Keep commercial blockers in a structured result separate from transport errors. Report queued → running → succeeded, failed or cancelled. Success describes job execution only. Deduplicate by workspace, action, input hash and configuration. After a crash mark uncertain jobs interrupted, verify intermediates and require explicit safe retry.

## B14 · Local user journey

Implement app/web/src/ with routes for dashboard, matters, intake, draft, document viewer, review, comparison, negotiation, templates, clauses, jurisdictions, legal updates, obligations, decisions and settings. Use one API client generated or checked against the schema. Test keyboard navigation, accessible labels, visible focus, narrow screens, export progress, empty states and recovery from interrupted work.

1. Setup shows local data location, offline status, parser support, version hashes and available models. Offer a built-in synthetic demo. No API key required. Missing dependencies explain which feature is unavailable.
2. Create matter captures party roles, objective, governing law, forum, seat, places, as-of, contract type, currencies and authority. Save incomplete intake with warnings.
3. Choose template or upload versions. Show unreadable sections, schedules expected vs supplied, duplicates, OCR provenance and selection of base version.
4. Draft wizard asks only applicable questions. Preview clause variants, affected references and unresolved placeholders. Do not lose answers when switching variants without warning.
5. Review shows document and issue side by side with exact quote navigation. Filter by priority, party, decision and coverage. Include clear, missing and excluded material.
6. Compare displays base and proposed text, changes to risk and alternatives. Negotiation view distinguishes internal reserve from external wording. A decision can accept a draft suggestion, reject or request facts. Recheck base hash on save.
7. Export offers review package and safe external preview separately. Unsupported native redline offers a labelled comparison table only on deliberate selection. Reopen a saved matter offline and reproduce its manifest.
8. Dashboard exposes open actions, expiring reviews and renewal candidates. Do not show unavailable or incomplete checks as green.

Target launch after implementation: install the app extra from a clean wheel, run `contract-intel app` on loopback, or use `docker compose up` with an explicitly bound local port and private persistent volume. Package static assets, no runtime CDN. A container must run unprivileged with minimal writable paths, no host socket and no embedded keys. Test offline after dependencies are installed. Never silently bind a public interface. Authenticate even local writes with a per-launch session, strict Host and Origin checks, CSRF protection, no permissive CORS, no tokens in URLs or logs and no network telemetry. Test malicious local web origins, symlinks, resource limits and parser timeouts.

### Starter configurations

Store synthetic defaults in config/presets/ with a versioned schema. Use organisation → matter → user presentation overrides. Security and authority limits may tighten only unless an authorised administrator explicitly changes policy. Show effective configuration and origin of each setting. Keep confidential overlays outside packaged paths.

| Preset | Open first | Guard |
|---|---|---|
| Solo lawyer | private matter and precedent picker | local-only storage |
| Law firm | client and matter selection | ethical walls and matter permissions |
| In-house | playbook deviations | delegated approval limits |
| Startup | short NDA and services wizard | explain missing commercial inputs |
| Procurement | supplier comparison | flag service and exit risk |
| Sales | customer paper review | keep pricing reserves internal |
| Technology | SaaS and data schedules | verify processing roles |
| Financial services | outsourcing and assurance | sector-specific scope review |
| Construction | variations and milestones | avoid unsupported standard forms |
| International trade | delivery and geography | screen unresolved territorial facts |
| Contract management | executed inventory | suppress draft-derived reminders |
| Research | synthetic fixtures | no live actions or client corpus |

## B22 · Closing and post-signature work

Record conditions, evidence, capacity, signatories, required consents, counterparts, delivery, dates and completion dependencies separately. Requested, received, reviewed, in-principle agreement, incorporation, signed, delivered and effective are distinct events. Allow correction by superseding event. Do not infer effectiveness or dispatch. Derive obligations only for an identified source version, with obligor, beneficiary, trigger, condition, date rule, jurisdictional calendar, evidence, owner, exceptions and uncertainty. Cover payments, credits, insurance, audits, change of control, consents, cure, renewal, notices, transition and destruction. Recalculate impacted obligations after amendment without erasing historical results.

Portfolio test: as of 1 January 2027 use a synthetic inclusive [day 0, day 90] query. Select supplier renewals with an expressly evidenced uncapped indemnity and notice strictly longer than 30 days. Fixtures at 0, 90 and 91 days, notice 30 and 31 days, missing indemnity schedule and superseded version distinguish match, excluded and unresolved. Cite each source. A missing cap is not proof of unlimited liability. Separate potential reminders from service of a notice.

## B24–B25 · Teams and integrations

Implement PostgreSQL parity, tenant-scoped transactions, SSO and explicit roles (viewer, editor, reviewer, administrator). Deny access by default. Test ethical walls, revoked grants, search, background jobs, object storage, exports and backups across two tenants. Verify encrypted transport and storage configuration, key rotation, restore to an isolated instance and retention handling. Require independent security review before shared exposure. Add local full-text indexing first. Semantic retrieval is optional, scoped and rebuildable, with deletion propagation.

For the Word add-in read only explicitly selected material. Show scope, return a preview, require deliberate application and recheck document fingerprint. If the document changed, require a new comparison. Simulate unavailable host APIs, existing tracking, cancellation and session expiry. Optional document-management connectors use minimum scopes, test tenants and explicit import/export previews. Never infer permission to send, sign or file.
