# Trace the impact of a proposed edit

From a checkout, run the offline command on the [fictional service agreement](../examples/clause-impact.json).

```sh
python -m contract_intelligence.cli clause-impact examples/clause-impact.json
```

Changing the definition of Charges in MSA:1.1 should lead a reviewer to check the following provisions in order.

1. MSA:8.1 uses Charges to determine the liability ceiling.
2. MSA:8.2 brings an indemnity under that ceiling.
3. MSA:9.1 refers to the treatment of service credits.

The notices clause is outside this chain. Changing the seed to SLA:schedule 1 should return MSA:9.1 alone. These are review candidates. An explicit reference does not establish that a commercial or legal outcome actually changes. No clause is rewritten.

## Input and evidence boundary

- Declare expected document IDs independently. Supply at most 64 documents with one chosen version per ID, exact text and its lowercase SHA-256 over UTF-8, preserving original line endings. Record the original binary separately. Do not select a governing version by date alone.
- Supply one or more changed unit IDs and up to 64 exact, case-sensitive terms to inspect. IDs are document ID, colon and normalised heading. Inspect the returned units for recognised headings and preamble. Offsets are zero-based Python Unicode character indices with exclusive ends. Each unit retains the version and text fingerprint. A text match cannot authenticate a supplied fingerprint.
- Put numbered clauses at the start of lines. For named attachments use a heading such as “Schedule 1 - Fees”. Numeric clause references stay in the same document. Named schedule, annex and appendix references require a unique heading across the bundle. Use an explicit document-local definition such as “Charges” means … or “Charges” shall mean … . Quotation marks must be straight double or curly double. Names are case sensitive.
- Each edge points from a referencing unit to its target. Its token starts at the given absolute offset within the source document. Reverse traversal reports dependent units in breadth-first order once. A cycle reports a witness and traversal terminates. When findings exist the graph is partial. Do not infer that an absent edge proves independence.
- Exit 0 means no finding under these limited rules, 1 requires review, 2 indicates invalid input or tool failure. Missing, blank or mismatched documents cannot supply evidence. Duplicate versions require manual selection. Two million characters and 10,000 units per request are the maximum supported sizes.

This increment of B04/B05 handles extracted text only. It cannot inventory unseen pages or files, resolve implicit legal dependencies, parse general Word tables, reliably recognise nested numbering or lists of references, or determine amendment precedence. Check the headings and sources manually. Keep private inputs and outputs outside the repository.
