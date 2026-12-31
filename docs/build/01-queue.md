# Execution queue

[Plan](../IMPLEMENTATION_PLAN.md) · [Engine](02-engine.md) · [Forms](03-forms.md) · [Worked matters](04-matters.md) · [Application](05-application.md) · [Law](06-law.md) · [Assurance](07-assurance.md) · [Evaluation](08-evaluation.md)

All tickets start **open**. Milestones describe scope, never a promise to publish. Default to the first unblocked incomplete ticket in order. Dependencies specify minimum prerequisites. B18 can begin after B06. Keep existing CI gates throughout. Legacy numbers refer to the retained December specifications, including their stricter safety and test requirements. Reuse existing passing behaviour and add missing tests before rewriting. If a listed file is absent, inspect equivalent functionality before creating it. Bare Python module filenames below are relative to contract_intelligence/. Test stems mean tests/test_<stem>.py unless an equivalent suite already exists.

## Small change protocol

1. Read AGENTS.md, the plan entry, this ticket, its old items and the linked chapter. Inspect current HEAD, open work, git status, callers, schemas, fixtures and relevant command help. Record any difference from the pinned baseline. Never reset another contributor's work.
2. Choose one observable outcome. For large tickets split by one reader, one writer, one form, one jurisdiction or one UI action. For each split write the failure fixture and clean control, implement the smallest change, run both, then run dependencies and regressions. A change in output semantics needs a version, migration, compatibility test and rollback example.
3. Write or update docs/build/progress/<ticket>.md with task and subtask, baseline SHA, prior evidence, affected paths, fixture IDs, commands, expected vs observed outputs, failures, unsupported cases, next exact action and reviewer. Use a subsequent evidence entry or CI link for the result SHA. Never invent a self-referential commit hash. No private content or live outputs.
4. Allowed states are open, in-progress, blocked, implemented, verified. Verified requires the ticket checks plus relevant chapter gates. Record external evidence as pending separately. Do not label a capability supported if its required external gate is pending. If blocked, document the specific dependency and continue independent work. No mass rewriting, score tuning, automatic release, installation, live service call or deployment.
5. At handoff give a clean diff summary, reproduction command, residual risks and next unblocked subtask. Update inventory only for real shipped assets. Keep roadmap targets separate.

## Copyable work order

> Build the first unverified subtask of B00 in docs/build/01-queue.md. Apply the small change protocol and linked acceptance tests. Read the current implementation before adding files. Preserve compatible behaviour and unsupported-input refusals. No external calls, production data, publication or legal certification. Stop after one reviewable increment and give the next exact subtask.

Replace B00 with the selected ticket. For B00 start with a read-only command and fixture census, then write tests for the offline NDA positive and partial negative controls. Do not change the skill first.

## B00 · Freeze evidence and public boundaries

Baseline · Requires no earlier ticket · Legacy 01 06 10 22 23 35

**Paths** — tools/check_release_docs.py, tests/test_release_ci.py, docs/FEATURE_INVENTORY.md

Census commands, adapters, versions, fixtures, hashes, network and private output paths. Capture clean install and replay supplied NDA.

**Test** — baseline: unmodified sample succeeds, partial sample remains incomplete, no network or source writes.

## B01 · Shared outcomes and migrations

Target 1.1 · Requires B00 · Legacy 01 02 05

**Paths** — __main__.py, cli.py, matter.py, decisions.py, validation.py

Inventory current return codes first. Add strict adapters, evidence aliases, reversible migrations and stale-decision handling.

**Test** — migration: legacy round trip, unknown label blocked, strict 0/1/2, default compatibility.

## B02 · Freeze benchmark before prompt changes

Target 1.1 · Requires B00 · Legacy 10 11 31

**Paths** — evaluation.py, eval_grader.py, agent_benchmark.py, knowledge/agents/evals/HUMAN_RUBRIC.md

Version scoring, register ten pilot inputs, separate blind export from adjudication and capture frozen baseline IDs.

**Test** — scoring: N/A, missing, critical and duplicate runs behave as specified.

## B03 · Counsel response contract

Target 1.1 · Requires B01 B02 · Legacy 13 15 16

**Paths** — SKILL.md, skills/contract-intelligence/SKILL.md, skills/contract-core/SKILL.md, core/, knowledge/workflows/ROUTER.md

Implement routing and linked practice guidance. Compare identical intake across entry points.

**Test** — counsel: one clause stays short, whole review covers all sections, role unknown stays explicit.

## B04 · Immutable intake and coverage

Target 1.2 · Requires B01 · Legacy 03 04 24 29

**Paths** — pack_inventory.py, pdf_ingest.py, ocr.py, extract.py, quote_verifier.py, completeness.py, clause_inventory.py

Fingerprint originals, extract stable units and reconcile expected versus observed material by document and page.

**Test** — coverage: missing page, table cell, duplicated quote and replaced file detected.

## B05 · Dependencies and version conflicts

Target 1.2 · Requires B04 · Legacy 14 25 26 30

**Paths** — cross_references.py, defined_terms.py, clause_dependencies.py, issue_precedence.py, chronology.py

Resolve only unique scoped references. Link conflicting amendments and preserve competing readings.

**Test** — graph: cycles terminate, undefined term flagged, date alone cannot resolve precedence.

## B06 · Bilateral cap pilot

Target 1.3 · Requires B03 B05 · Legacy 13 27

**Paths** — fallback_positions.py, package_validation.py, knowledge/clauses/, schemas/negotiation-position.schema.json

Ship dual reader before richer records. Implement cap example with authority and exception controls.

**Test** — positions: opposite parties get different concessions, missing mandate prevents acceptance.

## B07 · Migrate existing clause families

Target 1.3 · Requires B06 · Legacy 13 27

**Paths** — knowledge/clauses/playbook.json, knowledge/clauses/fallback-positions.json, knowledge_paths.py

Reconcile 21 IDs one at a time, retain v1 projection, add linked prerequisites and expand to first 40–60.

**Test** — catalogue: every ID resolves, missing side and circular prerequisites fail.

## B08 · Profiles and template compiler

Target 1.4 · Requires B07 · Legacy 13 14 18

**Paths** — knowledge/workflows/profiles.json, knowledge/playbooks/, template_engine.py, docx_tools.py

Map legacy routes, define question types, assemble dependency-ordered clauses, record provenance and unresolved values.

**Test** — compiler: same input produces same logical text, no dangling references or invented values.

## B09 · First complete services pack

Target 1.4 · Requires B08 · Legacy 06 18

**Paths** — precedents/, examples/matters/, tests/fixtures/

Implement the ten connected documents, both parties and missing/conflict variants in the worked matter.

**Test** — services: reconcile price, dates, hierarchy, defined terms, affected attachments and outstanding decisions.

## B10 · Supervised analysis and draft validation

Target 1.4 · Requires B09 · Legacy 06 15 16 34

**Paths** — nda_workflow.py, review_pipeline.py, draft_validation.py, providers.py, team.py, traceability.py

Reuse supplied-input mode. Add explicit model boundary, structured findings and independent delta verification.

**Test** — pipeline: forged quote, invented authority, stale decision and excess edit blocked.

## B11 · Native Word assurance

Target 1.5 · Requires B10 · Legacy 07 08 09 28

**Paths** — word_redline.py, report_export.py, tests/test_word_redline.py, docs/WORD_REDLINING.md

Build independent accept/reject oracle first. Expand only one supported feature per change.

**Test** — word: both projections match, existing unsupported fixtures fail closed, native app evidence per capability.

## B12 · Negotiation rounds and outputs

Target 1.5 · Requires B11 · Legacy 05 19 28 33

**Paths** — decisions.py, workbench.py, report_export.py, review_ui.py

Build round ledger, comments and draft-only dispositions. Separate internal and counterparty exports.

**Test** — rounds: rejected language stays absent, private fallback canary never appears externally.

## B13 · Standalone storage and API

Target 1.6 · Requires B10 · Legacy 22 33 34

**Paths** — app/server/, cli.py, pyproject.toml

Implement local capability checks, migrations, matter store, session security, jobs and read-only evidence endpoints.

**Test** — api: cross-matter IDs, path escape, stale writes, duplicate jobs and network attempts fail safely.

## B14 · Standalone desktop-browser workflow

Target 1.6 · Requires B12 B13 · Legacy 18 33

**Paths** — app/web/, app/server/, Dockerfile, compose.yaml

Build guided workflows and local startup without a plugin. Ship mock and deterministic modes first.

**Test** — browser: install, create, review, redline, export, restart, reopen and delete offline.

## B15 · Legal source engine and England/Wales

Target 1.7 · Requires B05 B08 · Legacy 17 32

**Paths** — authority_currentness.py, cross_border.py, knowledge/jurisdictions/, core/SOURCE_POLICY.md

Implement temporal and applicability checks then review a bounded England/Wales rule pack.

**Test** — authority: dates, scope, missing pinpoint, conflict and obsolete source correctly block reliance.

## B16 · India, Singapore and UAE modules

Target 1.8 · Requires B15 · Legacy 17 32

**Paths** — knowledge/jurisdictions/, examples/matters/

Build India and Singapore separately, then mainland UAE and DIFC. Test mixed transactions.

**Test** — regional: Dubai alone never selects DIFC and choice of law never suppresses mandatory-rule review.

## B17 · EU and US layers

Target 1.9 · Requires B15 · Legacy 17 32

**Paths** — knowledge/jurisdictions/, cross_border.py

Add EU plus national routing and federal plus NY, DE, CA modules. Keep uncovered local law explicit.

**Test** — federal: EU alone and US alone cannot yield full local-law assurance.

## B18 · Formal and numeric assurance

Target 2.0 · Requires B06 · Legacy 21 35

**Paths** — calculations.py, deadlines.py, formal/, formal-bridge/

Implement specified arithmetic, independent Python oracle and Lean proofs in small increments.

**Test** — parity: boundary vectors agree, ambiguous interpretation blocked, audits recorded.

## B19 · Integrated evaluation

Target 2.0 · Requires B02 B14 B16 B17 B18 · Legacy 10 11 12 31 35

**Paths** — eval_mutations.py, eval_grader.py, agent_benchmark.py, docs/EVALUATION_PROTOCOL.md

Run controlled pilot, freeze holdout and execute comparative evaluation only with authorisation.

**Test** — benchmark: protocol gates met or gaps reported as unverified.

## B20 · Reproducible candidate

Target 2.0 · Requires B19 · Legacy 23 35

**Paths** — tools/package_release.py, tools/sync_reference_bundle.py, docs/RELEASE_RUNBOOK.md

Verify manifests, standalone and adapters, private exclusion, rollback and upgrade evidence.

**Test** — release: fresh artefacts load correct versions without repository access.

## B21 · Regulatory monitoring

Target 2.1 · Requires B20 · Legacy 17 32

**Paths** — source_watch.py, authority_currentness.py, .github/workflows/source-watch.yml

Queue source changes and calculate downstream impact without editing law or documents.

**Test** — watch: cosmetic diff, commencement, withdrawal and outage all yield distinct outcomes.

## B22 · Closing and portfolio

Target 2.2 · Requires B20 · Legacy 19 20

**Paths** — workbench.py, obligations.py, deadlines.py, app/web/

Build conditions, executed-version evidence, amendment replay and reminder candidates.

**Test** — portfolio: test renewal query, missing evidence, supersession and notice boundaries.

## B23 · Catalogue and jurisdiction expansion

Target 2.3 · Requires B20 · Legacy 12 13 18

**Paths** — precedents/, knowledge/clauses/, knowledge/jurisdictions/, examples/matters/

Fill remaining inventory in reviewed batches. Expand local research coverage separately.

**Test** — expansion: release only reviewed cells with linked forms, tests and local evidence.

## B24 · Self-hosted teams

Target 2.4 · Requires B21 B22 B23 · Legacy 16 22 34

**Paths** — app/server/, app/web/, deploy/

Add PostgreSQL, SSO, tenant isolation, permissions, review queues and recovery controls.

**Test** — teams: isolation, revoked session, exports, audit trails and restore verified.

## B25 · Word add-in and integrations

Target 2.5 · Requires B24 · Legacy 08 09 22

**Paths** — integrations/word/, app/server/

Request explicit selection and preview, use same patch validator, add scoped opt-in connectors.

**Test** — addin: revocation, concurrent edit, cancellation and unsupported document cause no write.
