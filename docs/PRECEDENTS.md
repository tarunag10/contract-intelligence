# Drafting an operative provision

For ten longer instruments with schedules and Word comparisons, use [Agreement packs](AGREEMENT_PACKS.md).

The offline `precedents` tool covers the 171 identifiers in [the planned forms register](build/03-forms.md) with one distinct operative fragment per identifier. A fragment supplies a starting clause and review questions for incorporation into a larger document. The register's full document sets, annexes, execution blocks, conditional variants, local-law checks and specialist review remain separate work. No example represents approved terms.

## Try a fictional service level

Use a private working directory outside the checkout. Each output contains the supplied material in plain text. The catalogue includes fictional answers.

```sh
printf '%s\n' '{"action":"catalogue"}' > catalogue-request.json
contract-intel precedents catalogue-request.json > catalogue.json
printf '%s\n' '{"action":"example","form_id":"TEC-08"}' > example-request.json
contract-intel precedents example-request.json > input.json
contract-intel precedents input.json > result.json
```

For a new matter start with empty answers. Replace **every** example value before use. The example request for TEC-08 returns this editable structure.

```json
{
  "action": "draft",
  "form_id": "TEC-08",
  "role": "Customer",
  "answers": {
    "party_1": "Alex Example",
    "party_2": "Kim Example",
    "subject": "Cedar test environment",
    "term": "99.9 percent",
    "jurisdiction": "England and Wales",
    "objective": "Resolve credit formula and persistent failure before agreement"
  }
}
```

Review the extract in `text`. For example, a 99.9 percent target across 43,200 scheduled minutes allows 43.2 unavailable minutes before a miss, assuming no exclusions or rounding. Agree the interval, monitor, exclusions, credit calculation and relationship with other remedies. The tool does not calculate performance. Changing the role to `Provider` changes the proposed negotiation trade to a credit ceiling and protection from double recovery. It preserves the wording under discussion. Review whether that trade fits the economics before offering it.

## Integration and limits

* Read `forms[].fields` and `roles` from the catalogue. Party numbers follow the listed capacities, including a third where relevant. Supply one single-line string per question, at most 1,000 characters. The term field requires wording that fits the sample's grammatical position. Inspect the final sentence after substitution.
* The jurisdiction and objective are review context. Neither is inserted into the operative wording. Treat the complete result as sensitive because the negotiation notes repeat the objective. Supplying a jurisdiction does not verify applicable law.
* Missing values and duplicate party names block text generation. Unknown roles, forms, actions and extra keys raise input errors. These checks cannot establish identity, detect every contradiction, verify authority, or determine commercial suitability. Reconcile assumptions and references with the actual pack.
* The SHA-256 digest covers only the UTF-8 text, including line breaks. Keep the original request and review notes separately. A digest does not establish approval.
* Negotiation questions identify the other capacities and the form-specific dependency. Eight forms add paired bargaining alternatives. Remaining alternatives are group-level prompts that may be inapplicable. No position is attributed to the other party as fact.
* Treat all results as proposals for professional review. Notices require separate checks of contractual power, dates, service and receipt. The tool takes no external action.

Run `python -m unittest discover -s tests -p test_precedents.py` from the checkout. Tests compare catalogue identity and wording, exercise every question and role, and check blocked output and draft-only notice handling. They do not certify legal completeness.
