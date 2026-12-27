## Summary

Describe the change and the problem it solves (one or two sentences).

## Checklist

- [ ] I read `AGENTS.md`, `core/OPERATING_STANDARD.md`, `core/EVIDENCE_AND_RISK.md` and `core/SOURCE_POLICY.md`.
- [ ] The change keeps legal propositions separate from commercial preferences and playbook guidance; unverified rules stay marked unverified.
- [ ] Examples use fictional data only; no live contracts, party names, personal data, bank details, negotiation positions or privileged advice.
- [ ] No signing, sending, filing, service, termination, waiver, admission, settlement, payment or security-release automation was added.
- [ ] Lean proofs stay free of `sorry`, `admit`, `axiom` and `native_decide` (if any `.lean` file changed).
- [ ] Tests cover the behaviour change and existing tests were not deleted.
- [ ] The restrictive licence is unchanged.

## Tests and checks run

```sh
python -m contract_intelligence.cli validate
python tools/check_release_docs.py
python tools/sync_reference_bundle.py --check
PYTHONPATH=src REQUIRE_STRUCTURED_PDF=1 python -m unittest discover -s tests -v
python -m unittest discover -s formal-bridge/tests -v
```

Report observed results. State any check that could not be run, for example Lean, OCR tools or Microsoft Word.

## Notes

Any limitation, deferred work or reviewer caveat. Software tests, synthetic evals, live-model runs and lawyer review are separate evidence.
