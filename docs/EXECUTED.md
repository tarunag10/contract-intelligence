# Reconcile an execution copy and later amendments

The offline executed command replays an explicitly declared chain against the supplied text and returns a provisional instrument for one date. Use a private directory and fictional inputs. No signature is collected, authenticated or applied. The word operative means the calculated text under the caller's assumptions. It is not a legal finding.

## Try the fictional timeline

~~~sh
printf '%s\n' '{"action":"example"}' > executed-request.json
contract-intel executed executed-request.json > executed-demo.json
contract-intel executed executed-demo.json
~~~

The proposal allows 45 days to pay. The execution copy supplies 30 days, then two amendments change that to 21 and 14. Change as_of in the returned JSON and compare these expected outcomes.

| Date in 2027 | Expected result |
|---|---|
| 4 January | No effective instrument, output withheld |
| 5 January | Execution text, 30 days |
| 1 March | First consolidation, 21 days |
| 1 May | Still 21 days, later amendment shown as future |
| 1 July | Second consolidation, 14 days |

## Prepare the inputs

1. Supply action review, as_of in YYYY-MM-DD, documents and execution. Each document contains id, version and exact text. IDs and versions use ASCII letters, digits, dots, underscores and hyphens, at most 64 characters. Use distinct (id, version) pairs. The proposal and execution copy share an ID with different versions. Preserve source bytes and separately hash exact extracted UTF-8 text without whitespace or line-ending normalisation.
2. Identify the execution copy by id, version and sha256, with baseline_version and baseline_sha256 for the proposal. Record executed_on, effective_on, evidence, changes and amendments. Use an empty changes list only if the execution text exactly matches the baseline. Include an empty amendments list if none are known.
3. Each evidence object identifies a separate register by id, version, sha256 and quote. This pilot expects a unique entire line using the exact convention below. Braces denote substitutions. Preserve actual underlying authority records separately. Never manufacture a registration line to bypass missing evidence.

~~~text
Execution recorded for {id} {version} ({sha256}) on {executed_on}. Effective from {effective_on}.
~~~

4. Supply amendments in replay order. Each identifies its own id, version, sha256, dates, evidence and changes, plus base_version and base_sha256 for the immediate predecessor and result_version and result_sha256 for the independently expected consolidation. Use separate labels for each consolidated version. No date-based sorting or inference of priority occurs.
5. For each change provide exact before and after text of at most 500 characters each. Include sufficient context for a unique match. The old span must occur once in the predecessor and the new wording once in the supplied execution copy or amendment. Ranges must be disjoint. For insertions or deletions include retained text on both sides. The entire executed text must match the result of the declared edits. For amendments, check the result digest and inspect all remaining amendment language manually.
6. Inspect rows for source versions, hashes, dates, branch state, register evidence, exact anchors and zero-based Unicode offsets with exclusive ends. Any broken link withholds the operative document, including an invalid later link. Already checked rows remain visible. Never substitute a partial result for a verified chain.

## Limits

The supported chain contains one instrument, up to 32 amendments, 64 edits per step, 128 supplied documents and two million source characters. Version identities, statement wording and dates are supplied by the caller. Execution dates must not decrease or follow the corresponding effective date. Effective dates must strictly increase. Resolve simultaneous or retrospective instruments, conditions, side agreements, disputed delivery and competing authority separately. A human must check completeness, authority, disclosure, signatures and actual legal effect. The replay cannot detect a wholly omitted instrument or prove that quoted words apply to the intended clause.
