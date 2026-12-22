# Contributing

Contributions must keep the toolkit safe for supervised legal work.

- Use synthetic examples only. Never add live contracts, real party names, personal data, bank details, negotiation positions or privileged advice.
- Do not add signing, sending, filing, notice service, termination, waiver, admission, settlement, payment or security-release automation.
- Keep legal propositions separate from commercial preferences and playbook guidance. Cite an authority URL, pinpoint, jurisdiction, authority type and check date. Mark unverified rules as unverified.
- Do not add a rule or mark one approved without a named legal reviewer and date.
- Follow the existing schema fields exactly. Do not add approval fields or unknown keys.
- Keep Lean proofs free of `sorry`, `admit`, `axiom` and `native_decide`. A proof models only its stated inputs; it does not prove legality or authority.
- Add or update tests for behaviour changes. Report observed results and keep honest limits: software tests, synthetic evals, live-model runs and lawyer review are separate evidence.
- Preserve the existing restrictive licence.

Run before proposing a change:

```sh
python -m contract_intelligence.cli validate
python tools/check_release_docs.py
PYTHONPATH=src REQUIRE_STRUCTURED_PDF=1 python -m unittest discover -s tests -v
python -m unittest discover -s formal-bridge/tests -v
```
