# Source policy

## Authority hierarchy

1. Binding legislation and case law.
2. Retained EU law where applicable, and official court rules and guidance.
3. Regulator guidance.
4. Contractual terms negotiated by the parties.
5. Internal policy or playbook.

Contract terms are binding between the parties but are not a statement of law. The clause playbook is internal guidance, not a statement of law.

## Recording authorities

For each legal proposition record: authority URL, pinpoint, jurisdiction, authority type, effective date, last verification date and verification status. Re-check at point of use. If live checking is unavailable, mark `UNVERIFIED AT POINT OF USE`. Never fabricate a source, pinpoint or fact.

## Source registry

`knowledge/authorities/source-index.json` and `knowledge/authorities/rules.json` are seeded research starting points. They are an index, not legal currency. Every seeded source and rule is marked unverified and not legally approved. A source change is a review trigger, not an automatic rule update. A change must pass detect -> research -> approve -> publish with a qualified reviewer.

## Monitoring

`contract-intel source-watch` is read-only and offline by default. Network monitoring requires explicit `--allow-network`, an allowlisted official domain and an approved private runtime. A fingerprint change or fetch is not a legal update.

## Jurisdiction

This toolkit is scoped to England and Wales. Flag cross-border, foreign governing law, foreign jurisdiction or foreign mandatory rules for specialist review. Do not silently apply England and Wales law to them.

## Public repository

Public repositories hold synthetic data only. Never store live contracts, party names, personal data, bank details, negotiation positions or privileged advice in the public checkout.
