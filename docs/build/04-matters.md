# Worked matters and workflow acceptance · B06–B12

[Queue](01-queue.md) · [Forms](03-forms.md) · [Evaluation](08-evaluation.md)

All values below are fictional test inputs. They are neither client mandates nor statements of law. Public worked examples are teaching and regression fixtures. Keep comparative answers and unseen cases separate.

## M01 · Northstar Sample Customer and Lantern Sample Supplier

Create examples/matters/M01/ with README.md, request.json, manifest.json, originals/, extractions/, supplied/, expected/, versions/ and negative/. Generate Word fixtures from reviewed text with a repeatable script. Keep actual run outputs in new private directories. Store original and extracted hashes separately. Default to synthetic local input. No live model needed to reproduce the checks.

| ID | Instrument | Required link and seeded check |
|---|---|---|
| PRE-01 | Mutual NDA | permitted purpose and return obligations, check survival against MSA |
| COM-01 | MSA | parties, precedence, duration, liability and notices, controls SOW |
| TEC-01 | SaaS | service scope, authorised users and permitted data use |
| COM-20 | Statement of work | milestones, dependencies and acceptance linked to fees |
| TEC-08 | Service level schedule | availability definition, exclusions, credits and persistent failure |
| DAT-01 | Processing addendum | roles, instructions, subprocessors, return and deletion |
| DAT-10 | Security schedule | access, incident escalation and evidence |
| M01-PRICE | Pricing schedule | monthly fees, currency, taxes and dispute mechanics |
| M01-CHANGE | Change control procedure | request, impact assessment and documented authorisation |
| LIF-12 | Exit management schedule | export format, transition period, charges and deletion sequence |

PRICE and CHANGE are ancillary schedules within the pack. They do not inflate the 171-form count. Create an explicit version map for each. First build a complete bundle, then remove TEC-08 while retaining its incorporation reference, then restore it with a conflicting exclusive-remedy sentence. A missing annex must change coverage and prevent reliance on its contents. A conflict must link both instruments and show any supplied order of precedence.

### Intake and expected analysis

Customer wants recoverability during implementation, service continuity and data portability. Supplier wants a finite aggregate exposure, predictable fees and a practical exit. Use a twelve-month initial term starting 1 January 2027, monthly Charges of GBP 10,000 in advance, exactly one payment before a 15 January incident, a single illustrative covered claim of GBP 80,000, no prior claims, no tax and no applicable exceptions in the arithmetic fixture. Change one fact at a time for other tests.

Original clause 8.1 in COM-01 v1:

> The Supplier's total aggregate liability under this Agreement shall not exceed the Charges actually paid in the twelve months preceding the event giving rise to the claim.

Example supplied proposal, expressed as a fragment. The loader must bind the actual manifest hash, unique occurrence and byte or character convention before applying it.

```json
{
  "issue_id": "M01-I8",
  "patch_id": "M01-P8",
  "source": "COM-01-v1",
  "target": "8.1",
  "operation": "replace_text",
  "before": "the Charges actually paid in the twelve months preceding the event giving rise to the claim",
  "after": "the greater of GBP 60,000 and the Charges actually paid in the twelve months preceding the event giving rise to the claim",
  "scope": ["8.1"]
}
```

**Customer review.** One fee payment gives an illustrative GBP 10,000 ceiling, leaving GBP 70,000 of the claim above it under these assumptions. Ask for an agreed floor or an expressly defined paid-and-payable measure. The example floor produces a GBP 60,000 ceiling with GBP 20,000 above it. A ceiling is not a recovery prediction. Fees payable to date may still be small. Do not silently annualise.

**Supplier response.** Retain one shared aggregate, define the reference event and treatment of related claims, and resist stacking multiple annual limits. Offer to consider the floor in exchange for an agreed outer limit and explicit treatment of service credits, with exceptions reviewed separately. Require the represented party's authority before treating a concession as accepted.

**Alternative drafting exercise.** For a counterproposal using a fixed period, try “Subject to clause 8.4, the Supplier's total liability for all claims arising under or in connection with this Agreement in a Contract Year shall not exceed [amount] in aggregate.” Check that Contract Year, claim allocation, currency and clause 8.4 exist and agree. This changes the reset mechanism. Do not substitute it into the scoped edit or release it with unresolved terms.

### Round-by-round oracle

1. v1 review shows clause 8.1, its exact source, the affected party and calculation assumptions. Include apparently sound provisions in the ledger. A targeted rewrite must leave all other text alone.
2. v2 customer draft contains only the authorised change. Native reject returns v1, native accept returns the intended v2. Keep internal rationale separate.
3. v3 supplier counter removes the floor and introduces an exclusive credit remedy in TEC-08. Compare v1→v3 and v2→v3. Report the withdrawn protection and the new restriction even if the main agreement has no corresponding change.
4. Record needs-more-facts on the remedy and rejection of the floor proposal. Neither instruction permits implementing the rejected text. A decision tied to v2 does not automatically clear v3.
5. v4 is a proposed consolidated draft. Insert only eligible current proposals. Reconcile all changes, identify outstanding points, generate internal and external packages separately. No signature or binding agreement is inferred.
6. Create a separate synthetic execution evidence fixture for portfolio tests. Do not promote v4 simply because no blockers remain. Append an amendment changing the renewal period and prove both historical and current queries.

## Additional complete matters

| ID | Build the file set | Exercise and expected result |
|---|---|---|
| M02 · India–UK | COM-01, COM-20, DAT-01, IPR-01, pricing, transfer map, revised tax provision | Swap customer and service provider instructions. Track currency, withholding assumptions, background IP, locations and transfer mechanism. Missing recipient country blocks a definitive transfer answer. |
| M03 · acquisition | PRE-05, COR-01, COR-09, COR-10, conditions list, completion accounts, closing minutes | Link warranties to disclosures, compare aggregate cap and baskets, track a missing consent and inconsistent completion date. No fictional clearance of conditions. |
| M04 · Dubai–Singapore | TRD-03, territory map, target schedule, brand licence, arbitration proposal | Vary mainland/DIFC evidence independently of seat. Analyse exclusivity, shortfall, enforcement questions, delivery and termination stock. Missing venue detail stays unresolved. |
| M05 · financing | FIN-01, FIN-06, FIN-08, drawdown request, repayment schedule | Introduce conflicting interest period and missing security evidence. Calculate only explicit cash flows and escalate formalities. |
| M06 · employment boundary | CON-01, EMP-01, work description, remote addendum | Contrast label and actual control. Flag status, mandatory terms and place of work without determining status from the title. |
| M07 · NDA | Existing examples/nda plus new role and partial variants in a separate folder | Replay supplied results, flip discloser, omit purpose, add contradictory retention requirement. Never overwrite original fixtures. |

For each matter include instructions, original documents, buyer/seller or relevant opposing role, limited rewrite, full memo, alternatives, comparison, counterproposal, internal decision log, outstanding questions, provisional clean draft where allowed and post-signature checklist. Give each issue a locator and each expected refusal a reason. For six families create complete, incomplete and conflicting cases on both sides (36 runs before repeats). Add clean controls. Expand to 50+ distinct complete matters, 300+ worked examples and 100+ drafting exercises over reviewed releases. Reusing one matter in ten formats counts once.

## Internal package and external preview

Internal outputs include executive summary, detailed findings, redline, clean draft where permitted, negotiation positions, version comparison, open issues, obligations, authority ledger and verification record. Provide accessible HTML/Markdown and JSON first. Add DOCX, spreadsheet and PDF outputs with separate supported-format tests. Neutralise spreadsheet formula injection, escape HTML and reject executable links. External preview is an allowlist of explicitly selected draft documents and cleared comments. Scan metadata, hidden text, comments, revision authors, embedded parts and filenames for an internal-only sentinel. A hit blocks external preview. Nothing is dispatched.
