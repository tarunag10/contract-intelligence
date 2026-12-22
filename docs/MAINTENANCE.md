# Maintenance

## Routine checks

Run these after any change to registries, schemas, prompts or tools:

```sh
python -m contract_intelligence.cli validate
python tools/check_release_docs.py
PYTHONPATH=src REQUIRE_STRUCTURED_PDF=1 python -m unittest discover -s tests -v
```

## Knowledge changes

- Keep stable IDs. Do not reuse a removed ID for a different proposition.
- Update `knowledge/authorities/source-index.json` and `knowledge/authorities/rules.json` together. Record the check date and verification status.
- A rule entry must cite a source ID and an authority URL with a pinpoint. Do not mark a new rule `legal_reviewer_approved` without a named reviewer and date.
- Keep the clause playbook separate from law. It is internal guidance.
- A knowledge change triggers the formalisation review queue. It does not automatically update a formal rule mapping or mark a formalisation approved.

## Source monitoring

The weekly workflow runs the read-only watcher. It uploads reports even on failure and opens one deduplicated review issue for a set of change candidates. It never commits rule changes and never has a write token beyond issue creation. Treat every candidate as a review trigger.

## Schema and prompt changes

Changing a request, handoff, finding, authority, check or action field is a breaking change. Update the schemas, prompts, validator tests, evaluation cases and this changelog together.

## Security

Keep all matter data outside the public repository. Do not add OAuth credentials, e-signature connections, DMS connectors, bank feeds or case-management APIs. Report vulnerabilities as described in [SECURITY.md](../SECURITY.md).
