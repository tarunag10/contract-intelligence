# Offline drafting studio

This pilot assembles 16 original short-form English-language working drafts and offers 45 commercial clause families with 135 alternative texts. It runs locally from the Python package, without loading a provider, reading arbitrary template files or applying a jurisdiction module. The existing fallback register and M01 workflow remain separate. Counts here refer only to the studio.

## Try the fictional examples

From the source checkout after installation:

```sh
contract-intel studio examples/studio/catalogue.json
contract-intel studio examples/studio/COM-01.json
contract-intel studio examples/studio/customer-cap.json
contract-intel studio examples/studio/supplier-cap.json
```

Each example is a JSON request. Use the same object with `contract_intelligence.template_compiler.studio(payload)`. To work outside the checkout copy only the desired example or start with `{"action":"catalogue"}`. The response lists form fields, types, labels, bounds, synthetic examples and permitted family IDs. Examples are not implicit defaults in the compiler. Replace all fictional values with authorised inputs in a private environment. Keep all client drafts and internal reserves outside the public repository.

| Group | Forms |
|---|---|
| Preliminary | PRE-01 mutual and PRE-02 unilateral confidentiality |
| Commercial | COM-01 master services, COM-02 goods supply, COM-20 statement of work |
| Technology | TEC-01 hosted subscription, TEC-02 on-premise licence, TEC-07 support, TEC-08 service levels, TEC-14 proof of concept, TEC-15 migration |
| Data | DAT-01 processing instructions, DAT-07 AI procurement, DAT-10 information security |
| Lifecycle | LIF-01 variation, LIF-12 exit management |

Schedules and variations require a parent instrument identifier. Confirm the controlling version separately. For PRE-02 the Customer discloses and the Supplier receives. The mutual precedent covers both directions.

## Request boundaries

- `catalogue` accepts only the action.
- `options` requires a clause_id from the catalogue and role customer or supplier. It returns the proposed wording and opposing alternative, a compromise, practical considerations, a potential trade and an escalation trigger. Related IDs prompt separate review. They do not mandate insertion. Internal negotiation notes stay outside the agreement.
- `render` requires form_id and answers. Optionally map a subset of the listed clauses to customer, supplier or balanced in variants. Omitted choices use the compromise. The order of keys never changes clause order. Unrelated clauses, raw source overrides, unsupported fields and purported approval flags are rejected.

For example, request the customer view of the liability provision:

```json
{"action":"options","clause_id":"PB-LIAB-CAP","role":"customer"}
```

In the COM-01 example, change just PB-LIAB-CAP from customer to supplier. Compare the cap measurement dates and the risk of few payments before implementation failure. Confirm the actual fee schedule, single pool, exceptions, insurance and indemnity interaction. Neither proposal is an agreed commercial limit.

All dates use YYYY-MM-DD. Fee inputs are positive whole pounds excluding tax. Availability uses basis points, so 9950 renders as 99.50%. Single-line text fields reject angle brackets, braces, square brackets and control characters. Omitted, empty or null required answers leave visible placeholders and block completion. Reversed dates and indistinguishable parties block completion. Malformed values, markup, unrecognised fields and off-form choices raise ValueError. The CLI returns 1 for a blocked draft and 2 for malformed input.

## Review before use

Only the text field contains the proposed instrument. Its SHA-256 covers exact UTF-8 text. The separate record retains the selected variants and paragraph numbers. Complete means required answers were supplied and the implemented structural checks passed. The engine cannot determine whether a free-text instruction is true, a fee allocation is appropriate or combined choices are legally consistent. Check references, defined terms, remedies, dates, signing arrangements, sector requirements and local law. The processing instructions are not a certified statutory addendum. No draft authorises acceptance, signature or dispatch.

To extend the registry, add a typed field with a synthetic example in studio_forms.py, compose the clauses in an immutable Form, then add only applicable family IDs. New alternatives belong in role_library.py with reciprocal trade-offs. Exercise every role and remove each required input individually. Run `python -m unittest discover -s tests -p test_template_compiler.py` and check the generated language manually.
