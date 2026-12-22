# Worked example: fictional supply agreement with an amendment

This is a complete fictional walkthrough using only synthetic names and facts. It shows four states: blocked, draft, reopened after an amendment, and resolved with fresh evidence. At every state the output is a draft for professional review or blocked/provisional. No state approves signing, payment, notice service or termination.

Files are in [examples/worked-example](../examples/worked-example/):

| Step | File | Status | Why |
| --- | --- | --- | --- |
| 1 | [matter-request.json](../examples/worked-example/matter-request.json) | input | Synthetic supply agreement, two claims, per-claim vs aggregate cap wording. |
| 2 | [step-1-blocked.json](../examples/worked-example/step-1-blocked.json) | `BLOCKED_OR_PROVISIONAL` | Execution evidence missing and cap basis unresolved. |
| 3 | [step-2-draft.json](../examples/worked-example/step-2-draft.json) | `DRAFT_FOR_SOLICITOR_REVIEW` | Schedule and cap reading supplied; risks remain for lawyer review. |
| 4 | [amended-clause.json](../examples/worked-example/amended-clause.json) | amendment | New cap wording replaces clause 9.2 and adds a side letter. |
| 5 | [step-3-reopened.json](../examples/worked-example/step-3-reopened.json) | `BLOCKED_OR_PROVISIONAL` | Amendment changes the cap basis and precedence is unresolved. |
| 6 | [resolved-matter.json](../examples/worked-example/resolved-matter.json) | input | Fresh executed deed, precedence clause and claim schedule. |
| 7 | [step-4-resolved.json](../examples/worked-example/step-4-resolved.json) | `DRAFT_FOR_SOLICITOR_REVIEW` | Fresh executed amendment, precedence rule and authority evidence recorded. Still a draft. |

## Walkthrough

1. **Start blocked.** The intake records a supplier and customer, England and Wales governing law, two draft versions, two claims and a clause that says the cap applies "per claim and in aggregate". The execution method and the order of precedence are missing. The team cannot treat the draft as executed and cannot resolve the cap wording by assertion.
2. **Reach a draft.** The reviewer supplies the signed main agreement schedule and confirms the claims share one aggregate cap. The team records evidenced findings with exact quotes, keeps the interpretation question for a lawyer, and returns `DRAFT_FOR_SOLICITOR_REVIEW`. It does not authorise a claim or payment.
3. **Reopen on amendment.** A side letter changes clause 9.2 to a higher aggregate cap and refers to "the Order" without a precedence rule. The previous finding is stale. The team marks the affected finding `conflicting`, records `evidence.version_conflict`, and returns to `BLOCKED_OR_PROVISIONAL`.
4. **Resolve with fresh evidence.** The executed side letter, the Order and a precedence clause are supplied. Quotes are anchored to the new documents. The cap arithmetic uses the amended aggregate cap and labels the result an illustration. The team returns `DRAFT_FOR_SOLICITOR_REVIEW` with open questions for the lawyer, and states `human_approval_required: true` and `external_action_authorised: false`.

## Try it

```sh
python -m contract_intelligence.cli review examples/worked-example/matter-request.json
python -m contract_intelligence.cli compare-documents examples/worked-example/clause-v1.txt examples/worked-example/clause-v2.txt
```

The review command runs structural checks only with the mock/offline path. Live models require approved runtime and explicit limits. A generated draft is not proof of agreement, execution, service or approval.
