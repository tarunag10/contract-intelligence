# Precedents and clause backlog · B06–B09 and B23

[Queue](01-queue.md) · [Engine](02-engine.md) · [Examples](04-matters.md)

## Form identity and build order

171 planned form IDs across 15 groups include schedules, notices and ancillary instruments. They are not 171 existing agreements. Preserve the 29 working records under templates/ separately. Build the ten connected forms in the example first, then remaining PRE, COM, TEC and DAT, then COR, FIN, JVT, IPR, TRD, CON, EMP, DSP, LIF, BLD and REA. Prioritise user-directed work over this default. Within a group take the next unbuilt ID, maximum five per review batch. Keep retired IDs as tombstones. Do not inflate counts with variants, formats, translations or differently named duplicates.

For each form create precedents/<ID>/manifest.json, agreement.md or instrument.md, questionnaire.json, commercial-terms.json, drafting-notes.md, risk-checklist.md, negotiation-guide.md, schedules/index.json, jurisdiction-notes/index.json and examples/ with a synthetic completed document, issues, proposed edits and comparison. Generate editable DOCX from one canonical source in a versioned build directory. Include short, balanced, customer and supplier variants where meaningful. For other forms use actual roles or record why a variant is inapplicable. No blind substitution of party labels. Keep private playbooks outside source control.

Manifest fields: immutable form_id, version, title, instrument_type, parties and capacities, profile_ids, required_inputs, conditional_questions, clause_ids with stable order and variant constraints, allowed_overrides, schedules with required_if, precedence, related_forms, jurisdiction_refs, output_formats, support_status, source/provenance, review date and fixture IDs. Validate unique IDs, versions and all references. Detect incompatible or circular selections before rendering. Never duplicate copyrighted model forms or restricted standard texts.

Every listed form inherits the group's minimum intake and test, plus an instrument-specific positive, missing-term, contradictory term and adverse-party test. For each, first identify the legal purpose and the economic exchange, conditions and remedies. Name required annexes and cross-check local execution, filing, tax and specialist review needs. Treat notices as draft preparation only. Do not repurpose a jurisdiction-specific instrument by changing a heading.

## PRE · Preliminary

Perspectives — discloser / recipient. Capture purpose, permitted recipients, duration, binding sections. Required exercise — mark binding provisions and test a missing purpose.

- PRE-01 · Mutual NDA
- PRE-02 · Unilateral NDA
- PRE-03 · Multi-party NDA
- PRE-04 · Clean team agreement
- PRE-05 · Letter of intent
- PRE-06 · Memorandum of understanding
- PRE-07 · Heads of terms
- PRE-08 · Exclusivity agreement
- PRE-09 · Non-circumvention agreement
- PRE-10 · Due diligence access agreement

## COM · Commercial

Perspectives — buyer / supplier. Capture scope, quantity, price, title, risk, delivery. Required exercise — tie purchase orders to precedence and test conflicting price.

- COM-01 · Master services agreement
- COM-02 · Supply of goods
- COM-03 · Framework procurement
- COM-04 · Purchase order terms
- COM-05 · Terms of sale
- COM-06 · Manufacturing
- COM-07 · Contract manufacturing and tooling
- COM-08 · Original equipment supply
- COM-09 · Distribution
- COM-10 · Commercial agency
- COM-11 · Reseller
- COM-12 · White label supply
- COM-13 · Outsourcing
- COM-14 · Facilities management
- COM-15 · Managed services
- COM-16 · Maintenance and repair
- COM-17 · Professional services
- COM-18 · Marketing services
- COM-19 · Franchise
- COM-20 · Statement of work

## TEC · Technology

Perspectives — customer / vendor. Capture users, environments, licence metric, acceptance, uptime. Required exercise — tie service credits to remedies and test an outage.

- TEC-01 · SaaS
- TEC-02 · On-premise software licence
- TEC-03 · Custom software development
- TEC-04 · Implementation
- TEC-05 · Cloud hosting
- TEC-06 · API access
- TEC-07 · Software support
- TEC-08 · Service level schedule
- TEC-09 · Platform marketplace
- TEC-10 · Source code escrow
- TEC-11 · Systems integration
- TEC-12 · IT outsourcing
- TEC-13 · Cybersecurity services
- TEC-14 · Pilot and proof of concept
- TEC-15 · Data migration

## DAT · AI and data

Perspectives — controller / processor or provider / deployer. Capture roles, data classes, purposes, locations, training permission. Required exercise — map subprocessing and deletion, test prohibited reuse.

- DAT-01 · Data processing addendum
- DAT-02 · Controller data sharing
- DAT-03 · Joint controller arrangement
- DAT-04 · Data licence
- DAT-05 · AI services
- DAT-06 · Model licence
- DAT-07 · AI procurement addendum
- DAT-08 · Model evaluation
- DAT-09 · Training dataset supply
- DAT-10 · Information security schedule
- DAT-11 · Subprocessor agreement
- DAT-12 · Data clean room

## COR · Corporate and acquisitions

Perspectives — buyer / seller or founder / investor. Capture structure, valuation, cap table, conditions, approvals. Required exercise — tie disclosures to warranties and test missing authority.

- COR-01 · Share purchase
- COR-02 · Asset purchase
- COR-03 · Shareholders agreement
- COR-04 · Share subscription
- COR-05 · Investment agreement
- COR-06 · Founders agreement
- COR-07 · Convertible investment
- COR-08 · Option grant
- COR-09 · Disclosure letter
- COR-10 · Tax covenant
- COR-11 · Escrow
- COR-12 · Transitional services
- COR-13 · Management buyout
- COR-14 · Business transfer
- COR-15 · Earn-out schedule

## FIN · Finance

Perspectives — lender / borrower or guarantor. Capture principal, currency, drawdown, maturity, security. Required exercise — build repayment schedule and test a missed condition.

- FIN-01 · Term loan
- FIN-02 · Revolving facility
- FIN-03 · Intercompany loan
- FIN-04 · Shareholder loan
- FIN-05 · Bridge facility
- FIN-06 · Guarantee
- FIN-07 · Indemnity undertaking
- FIN-08 · Security agreement
- FIN-09 · Share charge
- FIN-10 · Debenture
- FIN-11 · Intercreditor agreement
- FIN-12 · Subordination agreement

## EMP · Employment

Perspectives — employer / employee. Capture work location, status, compensation, notice. Required exercise — check local mandatory terms and test ambiguous worker status.

- EMP-01 · Permanent employment
- EMP-02 · Fixed term employment
- EMP-03 · Part time employment
- EMP-04 · Executive service
- EMP-05 · Secondment
- EMP-06 · Remote working addendum
- EMP-07 · Bonus plan
- EMP-08 · Employee IP agreement
- EMP-09 · Separation agreement
- EMP-10 · Employment variation

## CON · Consultancy

Perspectives — client / consultant. Capture control, substitution, deliverables, tax, IP. Required exercise — test relationship against actual working arrangements.

- CON-01 · Individual consultancy
- CON-02 · Corporate consultancy
- CON-03 · Independent contractor
- CON-04 · Professional retainer
- CON-05 · Advisory board appointment
- CON-06 · Interim management
- CON-07 · Project consultancy
- CON-08 · Consultant work order

## IPR · Intellectual property

Perspectives — owner / licensee. Capture chain of title, field, territory, improvements. Required exercise — separate background rights and test missing assignment.

- IPR-01 · IP assignment
- IPR-02 · Copyright licence
- IPR-03 · Trade mark licence
- IPR-04 · Patent licence
- IPR-05 · Technology transfer
- IPR-06 · Know-how licence
- IPR-07 · Research collaboration
- IPR-08 · Royalty agreement
- IPR-09 · Brand coexistence
- IPR-10 · Joint development

## BLD · Construction

Perspectives — employer / contractor. Capture design responsibility, site, programme, delay, retention. Required exercise — map variation and completion certificates, test delayed access.

- BLD-01 · Works agreement
- BLD-02 · Design and build
- BLD-03 · Subcontract
- BLD-04 · Design appointment
- BLD-05 · Project management
- BLD-06 · Quantity surveying
- BLD-07 · Collateral warranty
- BLD-08 · Performance bond
- BLD-09 · Retention arrangement
- BLD-10 · Construction variation

## REA · Real estate

Perspectives — landlord / tenant or vendor / purchaser. Capture site, title, use, rent, duration, registration. Required exercise — check annexed plan and local formalities, test missing plan.

- REA-01 · Commercial lease
- REA-02 · Agreement for lease
- REA-03 · Occupancy licence
- REA-04 · Sublease
- REA-05 · Assignment of lease
- REA-06 · Rent deposit
- REA-07 · Property sale
- REA-08 · Property management
- REA-09 · Lease surrender
- REA-10 · Licence for alterations

## TRD · Trade and logistics

Perspectives — exporter / importer or carrier / customer. Capture route, named place, risk, customs, sanctions. Required exercise — test conflicting delivery and insurance responsibilities.

- TRD-01 · Export sale
- TRD-02 · Import purchase
- TRD-03 · International distribution
- TRD-04 · Export agency
- TRD-05 · Freight forwarding
- TRD-06 · Carriage of goods
- TRD-07 · Warehousing
- TRD-08 · Third party logistics
- TRD-09 · Customs brokerage
- TRD-10 · Consignment stock

## JVT · Joint ventures

Perspectives — majority / minority or partner A / B. Capture contributions, vetoes, deadlock, exit. Required exercise — simulate deadlock and missing funding.

- JVT-01 · Incorporated JV
- JVT-02 · Contractual JV
- JVT-03 · Consortium
- JVT-04 · Strategic alliance
- JVT-05 · Revenue sharing
- JVT-06 · Joint tender

## DSP · Disputes

Perspectives — claimant / respondent. Capture claims, releases, payment, reserved rights. Required exercise — test failed settlement instalment and release timing.

- DSP-01 · Settlement
- DSP-02 · Mutual release
- DSP-03 · Unilateral release
- DSP-04 · Standstill
- DSP-05 · Mediation agreement
- DSP-06 · Arbitration submission
- DSP-07 · Payment plan
- DSP-08 · Settlement confidentiality

## LIF · Lifecycle

Perspectives — continuing / affected party. Capture operative version, effective dates, delivery, consent. Required exercise — replay amendment and refuse automated service.

- LIF-01 · Variation
- LIF-02 · Novation
- LIF-03 · Assignment
- LIF-04 · Consent
- LIF-05 · Waiver
- LIF-06 · Renewal
- LIF-07 · Extension
- LIF-08 · Non-renewal notice
- LIF-09 · Termination for cause notice
- LIF-10 · Termination for convenience notice
- LIF-11 · Breach and cure notice
- LIF-12 · Exit management schedule
- LIF-13 · Change control schedule
- LIF-14 · Amended and restated agreement
- LIF-15 · Completion certificate

## Clause inventory

Start with the existing 21 PB identifiers. The following subjects are a gap analysis queue. Match each to an existing family or add a stable PB ID. For example, a floor is usually an option within PB-LIAB-CAP. Require a materially different legal function before counting a new family. Aim for 100–150 families, 500–1,000 distinct operative alternatives and at least 500 substantive role/position records over time.

- **Economics** — price basis, payment dates, invoice evidence, disputed amounts, set-off, taxes, withholding, currency, price indexation, expenses, minimum commitments.
- **Services** — scope, order precedence, milestones, acceptance tests, deemed acceptance, defect cure, availability, service credits, chronic failure, maintenance windows, support escalation.
- **Performance** — delivery point, title, risk transfer, inspection, rejection, returns, forecasts, inventory, packaging, customer dependencies, business continuity.
- **Liability** — cap floor, annual reset, subcap, carve-outs, related claims, defence control, settlement control, mitigation, warranties, warranty period, exclusive remedies.
- **Technology** — background IP, foreground ownership, licence grant, sublicensing, open source, escrow, feedback, interoperability, AI inputs, output use, model training.
- **Privacy** — processing scope, subprocessing, transfers, breach notification, security controls, audit, retention, deletion, access requests, assistance, data localisation.
- **Governance** — steering committee, key personnel, substitution, subcontracting, reporting, records, audit costs, conflicts, anti-bribery, export controls, competition safeguards.
- **Lifecycle** — initial term, auto renewal, suspension, insolvency triggers, cure periods, transition services, portability, survival, accrued rights, return of property, change of control.
- **Corporate** — conditions precedent, completion, disclosures, earn-out, claim thresholds, baskets, time bars, reserved matters, deadlock, pre-emption, tag rights, drag rights.
- **Finance** — drawdown, repayment, prepayment, floating rate, financial covenants, default events, acceleration, ranking, perfection checklist, release of security.
- **General** — governing law, arbitration seat, language, third party rights, severability, waiver, counterparts, e-signatures, further assurance, non-reliance.

Each new family ships with drafting notes, alternative sample text, reciprocal role analysis, operational consequence, exchange, applicability limits, authority references where necessary, prerequisite and conflicting provisions, a numerical or practical example and tests. Include concise and enterprise wording when useful. Duplicate text, cosmetic rewrites and untranslated placeholders cannot count as alternatives. Each form needs a compatibility matrix by role, module, version and format. A passed English-language rendering does not certify local law.
