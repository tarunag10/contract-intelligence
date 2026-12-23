# M01 liability negotiation pilot

Run `contract-intel negotiate-cap INPUT.json` with this fictional [services matter](build/04-matters.md). The same offline calculation is available as `contract_intelligence.negotiation.negotiate_cap(data)`. This is an isolated PB-LIAB-CAP exercise. The legacy fallback register remains unchanged.

```json
{
  "role": "customer",
  "paid_gbp": 10000,
  "floor_gbp": 60000,
  "claim_gbp": 80000,
  "prior_gbp": 0
}
```

Repeat with `"role": "supplier"` and compare the wording, commercial explanation, conditional compromise, requested exchange and escalation trigger. The customer seeks a minimum amount for early implementation failure. The supplier puts all claims in one pool measured at the first event. That first-event proposal changes how the measurement date works. The customer text preserves the claim-event wording and therefore requires clarification if multiple events give different measurement dates.

Supply whole pounds from 0 through 2⁶³−1. All fields are required. The engine rejects additional fields, including purported approval or authority. Enter Charges actually paid in the relevant preceding twelve months, the proposed minimum, the current covered claim and amounts already consumed from the same aggregate. No dates, party mandates or source documents are inferred. The two illustrations use the same paid figure. If reference dates differ, calculate each fee base separately and rerun with the corresponding inputs. Never add a floor to paid fees or assume annual fees were received.

| Calculation | Paid only | Higher of floor and paid |
|---|---:|---:|
| Aggregate (GBP) | 10,000 | 60,000 |
| Remaining before current claim | 10,000 | 60,000 |
| Amount of claim within remaining capacity | 10,000 | 60,000 |
| Amount above remaining capacity | 70,000 | 20,000 |

For each aggregate, subtract prior use with a minimum remaining capacity of zero. The lesser of remaining capacity and claim is within the illustration. Subtract that amount from the claim for the shortfall. Prior use exceeding the pool is separately reported as `prior_excess_gbp` and flagged for reconciliation. The figures cannot predict liability or recovery.

Review the defined term Charges, source version, scope of the cap, indemnities, exclusions, service credits, insurance, overlapping claims and pricing. A zero floor offers no protection beyond the paid basis. The output contains internal negotiating positions. Keep them private. Only the numbered wording is intended for review as proposed contract text. No concession, acceptance, external action or change to the underlying agreement is authorised.

Run `python -m unittest discover -s tests -p test_negotiation.py` for role, pool, input and mandate controls.
