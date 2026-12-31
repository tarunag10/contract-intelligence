# Offline closing checklist

Use the `closing` command with a local JSON request or call the Python function. Start with the editable fictional request below.

```python
from contract_intelligence.closing import check

request = check({"action": "example"})
report = check(request)
assert report["blockers"] == ["insurance: event_overdue"]
```

The example separates a reported bank consent, a missing certificate and a reported waiver supported by a prior delegation. It does not supply a signature, decide whether a condition was actually fulfilled, waive a right, send notices or authorise completion.

## Preparing the snapshot

- Provide `action` equal to `review`, an ISO calendar date `as_of`, `documents` and `conditions`. Select one version of each document before running. Retain earlier revisions separately. Each document has an `id`, `version` and verbatim `text`. Use short ASCII identifiers with letters, numbers, hyphens, underscores or dots, beginning with a letter or digit.
- Each condition requires an `id`, `title`, `source`, `due` (YYYY-MM-DD or null), `depends_on` (list of prerequisite condition IDs), `waivable` (boolean) and `event` (object or null). A null date means no supplied deadline. Check that assumption independently.
- The source and every evidence citation use `{"id":"terms","version":"v2","quote":"The bank must consent to the transfer."}`. Match the exact, unique passage within the selected document. Use null when evidence is missing. Reported offsets are zero-based Unicode character positions with an exclusive end. Hashes identify supplied UTF-8 text, not the original signed file.
- A reported event needs `kind` equal to `satisfied` or `waived`, `date`, `evidence` and `authority`. The authority is null or an object with `date` and `evidence`. Supply an independently evidenced earlier delegation for every waiver. A waiver also requires waivable to be true. Every dated quotation must contain exactly one ISO date matching its supplied date. Use separate, non-overlapping passages for the obligation, event and delegation.
- Use at most 100 documents and 100 conditions, 100,000 characters per document, 500,000 combined, 500 characters per quote and 160 per title. Invalid structures fail validation. The checker does not interpret the quoted language or infer which agreement prevails.

## Reading the results

An absent event is pending through the due date and overdue afterwards. An event after its deadline, a future event, an unresolved prerequisite or an ambiguous date blocks reliance. Prerequisites and delegation must precede the event strictly. Same-day ordering requires manual investigation. Cycles block the entire graph. The order of the condition array does not determine chronology.

A clear row means only that the reported selection passed these mechanical checks. Review all issues, even for pending rows. An empty checklist cannot pass. An overall `ok` status does not establish coverage, identity, capacity, signatory authority, authenticity, binding legal effect, completion or permission to act. Verify all of those against the original materials.

Run `python -m unittest discover -s tests -p test_closing.py -v` to reproduce the checks.
