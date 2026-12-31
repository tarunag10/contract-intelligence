# Jurisdiction research triage

Use `jurisdiction` with a private JSON input file or call `contract_intelligence.jurisdiction.assess` locally. This tool evaluates one research question at a time. It cannot determine governing law, legal validity or applicable mandatory rules. No URLs are fetched. All research requires fresh authority checks and qualified local review. Expect unresolved blockers even on a successful assessment.

## Discover the questions

Submit `{"action":"catalogue"}` to list the scope, question, pinpoint, source URL, research note, source type and proposed drafting check for each module. Pick the exact ID after considering the parties, performance, forum, arbitration seat, data flows, transaction type and relevant dates.

| Region | IDs |
|---|---|
| UK and Europe | england-wales, european-union, germany, france, netherlands, switzerland |
| Americas | us-federal, us-new-york, us-delaware, us-california, canada |
| Asia and Pacific | singapore, india, hong-kong, australia |
| Middle East | uae-mainland, difc, adgm, saudi-arabia |

The 19 IDs are topic prompts. For example, the Canadian question is scoped to Ontario electronic records. US federal and state topics are separate. A mention of Dubai alone cannot select a legal regime. For mixed matters run every relevant question separately and retain the unresolved overlaps for review.

## Record the evidence

```json
{
  "id": "uae-mainland",
  "answer": "contested",
  "evidence": "Synthetic order A identifies mainland performance. Addendum B disputes the location.",
  "date": "2026-06-01",
  "transaction": "amendment",
  "before": "Fictional wording A",
  "after": "Fictional wording B"
}
```

Use **yes**, **no**, **unknown** or **contested** to answer the selected question. Include the document ID, version and locator in the evidence field (maximum 500 characters). Evidence is supplied by the reviewer and is not automatically authenticated. A supported yes calls for research. A supported no excludes only the narrow topic on supplied facts. Missing evidence, unknown answers and disputes retain unresolved facts. Blank dates require follow-up. Use YYYY-MM-DD and one of new, existing, amendment or unknown.

The example returns facts_unresolved and a substantive_candidate source change. The UAE mainland module compares the supplied event date with its configured 1 June 2026 boundary. It distinguishes before, on_or_after and unknown. That comparison establishes no transitional treatment. Check instrument status, controlling language and separate formation, amendment and performance dates. Other modules do not model a commencement boundary.

For explicit effective windows, review deadlines, conflicts and predecessor checks, use the separate [source review command](SOURCE_REVIEW.md) with independently obtained material.

## Check currency independently

Either omit both source snapshots or supply both as strings up to 200,000 characters each. Use a nonblank baseline. Raw and whitespace-normalised SHA-256 digests support comparison. Unchanged text can still be stale. A blank replacement means unavailable. Whitespace differences or substantive candidates trigger investigation. No change event edits rules or contracts.

The research date is a fixed provenance label. The tool has no automatic source expiry, consolidated-text validation, amendment history or live regulatory monitoring. Historical entries, commentary, regulator guidance and pending research cannot substitute for operative primary sources. Even legislative entries require current dates, applicability, exceptions and any relevant decisions to be checked independently.

Run `python -m unittest discover -s tests -p test_jurisdiction.py -v` for routing, source state and boundary tests. These tests assess software behaviour only.

The impact list maps a research topic to candidate drafting families and the registered short forms that include them. It does not decide applicability or scan saved matters. For example, a changed negligence provision should prompt review of PB-LIAB-CAP and each form that includes it. A California employment restraint has no matching employment form in this commercial catalogue, so both lists are empty. Always review custom clauses separately.
