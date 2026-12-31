# Jurisdiction packages and change control · B15–B17, B21, B23

[Queue](01-queue.md) · [Matter fixtures](04-matters.md)

This is a programme of research and implementation. No jurisdiction below is certified. Do not fill in a rule from memory or convert an illustrative clause into law. Separate neutral drafting, local issue spotting, source-verified propositions and qualified review in the capability matrix. Permit a useful provisional draft while withholding unsupported legal conclusions.

## Applicability before advice

Capture contract type, commercial or consumer status, bargaining context, party capacity and establishment, sector, governing law, forum, arbitration seat and rules, performance, delivery, assets, data flows, affected individuals, execution location and dates. Store each as known, contested or unknown with evidence. Use separate predicates for each rule. Unknown must not evaluate as false. Record reasons to include, exclude or defer. Route conflicting rules to a qualified local reviewer. Never resolve them mechanically from geography alone.

Directory per module: knowledge/jurisdictions/<id>/jurisdiction.json, authorities.json, mandatory-rules.json, clause-variations.json, legislative-changes.json, drafting-checklist.md and notes on formation, liability, remedies, limitation, execution, data protection and disputes. Reuse existing knowledge/authorities IDs. Keep one source record and reference it. Include language, controlling text, translation status, court level and appeal or supersession status when relevant.

| Wave and module ID | Research first | Regression question |
|---|---|---|
| 1 england-wales | formation, exclusions, remedies, deeds, notices, privacy and execution | Does a negligence exclusion need a separate rule check? |
| 1 india | contract, arbitration, state stamping, electronic execution, tax questions, privacy commencement | What changes with state, instrument or date? |
| 1 singapore | exclusions, privacy, arbitration, trade and execution | Does a Singapore seat change the governing law input? |
| 1 uae-mainland | civil and commercial transactions, transitions, execution, forum and language | Which dates and regime evidence are missing? |
| 1 difc | contract, remedies, jurisdiction and financial-centre scope | Is there evidence linking the transaction to this framework? |
| 1 european-union | data processing, AI, digital regulation, consumer and distribution rules | Which national implementation or local contract questions remain? |
| 1 us-federal | applicable federal subject matter, sectoral rules and arbitration | Which state issues are unaddressed? |
| 1 us-new-york | goods, commercial remedies, finance and choice of law | Is a services contract being treated as a sale without analysis? |
| 1 us-delaware | corporate authority, investor rights, acquisitions | Does incorporation alone select governing law? |
| 1 us-california | privacy, employment, restrictions and technology | Which facts trigger the individual rule? |
| 2 adgm | commercial rules, courts and finance | Is another financial centre incorrectly treated as equivalent? |
| 2 germany | standard terms and liability | Were terms negotiated or standardised? |
| 2 france | mandatory commercial rules and remedies | Which domestic rule still requires checking? |
| 2 netherlands | distribution and international sales | Which conflict and cross-border facts are missing? |
| 2 australia | unfair terms, consumer and small-business coverage | Which party characteristics matter? |
| 2 hong-kong | trade, commercial remedies and arbitration | Are venue and seat kept separate? |
| 3 canada | provincial contract law and privacy | Is province known? |
| 3 saudi-arabia | commercial transactions and local regulatory requirements | Which formalities and language checks remain? |
| 3 switzerland | obligations, finance and cross-border contracts | Does sector or location require another review? |

These are research questions. For every module deliver one source-backed proposition, one expressly out-of-scope control, one missing-facts case, one conflicting-source case, date boundaries, local reviewer evidence and a form-specific change before expanding topic counts. Mark other topics uncovered. A jurisdiction flag cannot unlock all forms.

## Source starting points

Reopen and verify current text, amendments, territorial extent, commencement, transitional provisions, exceptions and relevance at implementation and point of use. Retain permitted pinpoints and fingerprints. Check reuse rights before storing extracts. No wholesale republication.

- [England and Wales research example](https://www.legislation.gov.uk/ukpga/1977/50/section/2) and [Singapore legislation](https://sso.agc.gov.sg/Act/UCTA1977) — test that similarly named instruments remain separate.
- [EUR-Lex](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng/) — scope Article 28 research to the actual processing roles and current applicable text.
- [India MeitY commencement material](https://www.meity.gov.in/documents/act-and-policies/enforcement-timeline-for-the-dpdp-act-2025-gDOxUjMtQWa) — verify against the applicable Gazette notifications and provision-specific dates.
- [UAE legislation](https://uaelegislation.gov.ae/en/legislations/4011/download) and [DIFC legal database](https://www.difc.com/business/laws-and-regulations/legal-database/difc-laws/contract-law-difc-law-no-6-2004) — verify separately, including status and replacement texts.
- [New York UCC research example](https://www.nysenate.gov/legislation/laws/UCC/2-719) — verify transaction scope before linking to a remedy clause.

## Record, review, publish

1. Record source ID, official URL, issuer, authority type, title, jurisdiction, pinpoint, publication, retrieval timestamp, version, permitted excerpt or digest, relevant dates and status. Guidance, binding authority, contract text and internal policy need different types.
2. Record rule ID and version, proposition, predicates, exclusions, exceptions, uncertainties, source IDs and pinpoints, valid-from and valid-to, transitional tests, verified-at, review-by, reviewer reference, supersedes, affected forms/profiles/clauses and synthetic test IDs. Separate legal validity time from the time the system learned of it. Keep prior records readable.
3. For a synthetic rule published 1 March, applicable to new arrangements from 1 July, test 30 June, 1 July and 2 July, existing vs new agreement, an amendment with uncertain transitional treatment and an unknown date. Mark all examples fictional. Missing dates or unreadable authority prevent a current-law claim. Separate historic execution analysis from current performance.
4. Model states discovered → triaged → researched → independently reviewed → released → superseded or withdrawn. Failed retrieval, conflict, staleness and withdrawal prevent reliance. Human legal review must bind the actual rule and source versions. Record reviewer evidence privately where necessary.
5. Extend source_watch.py and existing read-only workflow. Keep installed monitoring off by default. Opt-in schedules use allowlisted official sources, bounded requests, redirect checks, timeouts, rate limits and no private query data. Public CI may inspect public source records only. Test supplied snapshots offline. Never pass private contracts into public Actions.
6. Compare raw and normalised fingerprints. Route cosmetic change, new publication, delayed commencement, repeal, inaccessible source and substantive amendment separately. Deduplicate repeated events. Prepare a review note with old/new pinpoint, uncertainty and impact graph source → rules → clause variants → forms → private matter candidates. No automatic rule, executed-document or advice changes.
7. Example: a fictional processor instruction requirement changes. Identify affected DPA, SaaS and outsourcing schedules, count private matches locally, show the proposed wording and reviewer, leave existing documents untouched. On withdrawal mark affected outputs stale, roll back the knowledge version and repeat the tests. Never upload the portfolio.
