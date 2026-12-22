# Source verification

Every legal proposition used in a matter must record:

- the authority title and URL;
- the pinpoint reference (section, paragraph or page);
- the jurisdiction;
- the authority type (binding legislation, case law, retained EU law, official guidance, court rules, regulator guidance, contract terms or internal playbook);
- the effective or check date;
- the verification status (`verified` or `unverified`);
- any transitional or scope note.

The indexes in `knowledge/authorities/source-index.json` and `knowledge/authorities/rules.json` are research starting points. A source or rule entry is not a statement that the law is current. Check the primary source at the point of use. If live checking is unavailable, mark the proposition `UNVERIFIED AT POINT OF USE` and record the gap.

`python -m contract_intelligence.cli source-watch` is read-only and offline by default. With `--allow-network` and an allowlist it records technical change candidates. A hash change or fetch is a review trigger only. It does not update rules, approve law or create a legal conclusion.

A change follows this sequence:

1. Detect: the watcher records a candidate.
2. Research: a qualified reviewer checks the primary source and affected rules.
3. Approve: the reviewer records the decision and date.
4. Publish: only an approved change updates a rule or playbook entry.

Cross-border, foreign governing law, foreign jurisdiction or foreign mandatory rules require specialist review. Do not silently apply England and Wales law to them.
