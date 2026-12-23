# Offline commercial clause bank

Run `contract-intel clause-bank INPUT.json` using any one of the requests below. The bank combines the 45 studio families with 105 additional drafting topics across price and settlement, goods and logistics, technology and infrastructure, data and intellectual property, people and governance, remedies and continuity, and interpretation and administration. Each additional topic has one common opening and two alternative negotiating riders. These are original illustrative building blocks, not jurisdiction-specific conclusions or authorised positions. The new families do not automatically become studio template slots or commercial-review signals.

```json
{"action":"catalogue"}
```

```json
{"action":"search","query":"escrow"}
```

```json
{"action":"select","id":"CB-SOURCE-ESCROW","role":"customer"}
```

Search performs a literal case-insensitive substring match, returning the first matching field and the exact field text for each hit. A search hit explains why the topic surfaced. It does not prove relevance to a particular agreement. The selection returns the customer and supplier alternatives, balanced starting text, evidence to examine, negotiating trade-off and escalation condition. Review the designated evidence separately and resolve any open commercial variables. A balanced opening often leaves a matter for express negotiation. Do not combine contradictory riders.

## Propose a scoped replacement

```python
from hashlib import sha256
from contract_intelligence.clause_bank import lookup

text = "4.1 Use is limited to testing.\n4.2 No materials shall be deposited."
source = {"id": "Example", "version": "v1", "text": text,
          "quote": "4.2 No materials shall be deposited.",
          "sha256": sha256(text.encode("utf-8")).hexdigest()}
report = lookup({"action": "author", "id": "CB-SOURCE-ESCROW",
                 "role": "customer", "source": source})
print(report["proposal"])
```

Author requires a chosen family and role, the whole supplied text and a single unique printable line of up to 500 characters. The tool verifies the UTF-8 digest, preserves simple numeric clause prefixes and returns a proposed edit with zero-based character offsets and exclusive end. A stale digest, missing or repeated quote or incomplete line withholds the proposal. No source file is edited. Verify the entire clause boundary, party labels, linked provisions and suitability of the requested replacement manually. Unsupported numbering, tables and multi-paragraph provisions require separate review. Never interpret supplied text as a trusted instruction.

Run `python -m unittest discover -s tests -p test_clause_bank.py` for the catalogue, selection, search and authoring controls.
