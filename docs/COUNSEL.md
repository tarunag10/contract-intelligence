# Commercial review workspace

Use the [local Python workspace](LOCAL_WORKSPACE.md) on POSIX with fictional material. The portable HTML edition has a smaller toolset. These screens run on loopback without model credentials. Assessment requests are stateless. Save the evidence record and internal draft separately, outside Git. Local downloads are plaintext even when a workspace database is encrypted.

## First exercise

1. Open **Commercial review**. Run the example with both the MSA and SLA. Inspect the actual quote, surrounding definitions, period, charge basis and interaction between the aggregate, IP indemnity and service credits. An early claim of £80,000 with £10,000 paid could leave £70,000 above a paid-fees ceiling, assuming no prior erosion and the claim falling inside it. A £60,000 floor would still leave £20,000 above the ceiling. These are illustrative instructions and arithmetic only.
2. Change the role to supplier and rewrite the objective. Compare proposed exposure, concession requested and escalation triggers. A finite aggregate with an agreed charge basis may be important to a supplier. Consider a separate IP sublimit and whether it erodes the aggregate. Verify insurance, exclusions and any mandatory rules before choosing wording.
3. Restrict edits to MSA:8.1. Inspect issues elsewhere even if no replacement is requested there. Remove the SLA while retaining its expected ID. Resolve the missing schedule before relying on any result. The inventory only knows about supplied and declared material. Lexical matches do not establish legal meaning or exhaustive coverage.
4. Choose **My files** to clear the fictional terms. Provide all expected IDs, unique versions and one file per entry. Use a single-line objective. Read extraction limitations. Reconcile scans separately with [Check OCR](PAGE_CHECK.md). Inspect layout, tables, annotations, hidden changes and attachments in the original. A text locator need not be a printed page. Use [document verification](DOCUMENT_STUDIO.md) separately for exact redlines and [three-file checks](WORD_CHECK.md) before handing over.
5. Run **Model exposure** for more detailed scenarios using [explicit units and assumptions](EXPOSURE.md). This does not parse wording into rules. Use [Transaction drafts](TRANSACTION_DRAFTS.md) for a share purchase, shareholders agreement, term loan, limited payment guarantee or contractual JV exercise. Select the form, inspect permitted choices, then replace the role, answers and options together. Verify terms, local formalities and missing schedules. These are teaching drafts.

## Reproduce and extend

From a fresh temporary folder with the CLI installed, run the following commands. The same commands are available after the archive filename when using the Python application.

```sh
printf '%s\n' '{"action":"example"}' > example.json
contract-intel counsel example.json > request.json
contract-intel counsel request.json > record.json
printf '%s\n' '{"action":"run","mode":"full"}' > checks.json
contract-intel counsel-eval checks.json > results.json
```

See [commercial rules](COMMERCIAL_REVIEW.md) and [evaluation protocol](COUNSEL_EVAL.md). For file review use the review-files command. Remove action and commercial.documents from request.json and supply top-level files containing id, version, name and content (standard base64). Limit each file to 700 KiB, the list to 12 and the request to 6 MiB. The record links text offsets to extraction units and original file digests. The request digest refers to normalised review inputs. Keep original bytes separately.

## Local law and changes

The commercial status concerns document checks. Legal status always remains unverified. No research route grants clearance. Select all potentially applicable regimes independently of the choice of law, seat and forum. In the advanced questions field paste an array like this to override the single selection.

```json
[{"id":"england-wales","answer":"unknown","fact":{"document_id":"MSA","version":"v1","quote":"actually paid"},"event_date":null,"source_record":null},
 {"id":"singapore","answer":"unknown","fact":null,"event_date":null,"source_record":null}]
```

Answers can be yes, no, unknown or contested. A quote proves only the presence of text. Supply the relevant event date and a [source-review request](SOURCE_REVIEW.md) matching the regime and assessment date. Recheck commencement, amendments, transitional rules and local interpretations against primary texts. Re-run on each changed version and compare the source hash, affected issues and wording. No background legal feed runs.

Research starting points include UK UCTA sections 2 and 11, Singapore PDPA section 26C, Indian Contract Act sections 73 and 74, EU GDPR articles 28 and 33, US federal arbitration and New York sales law, and the UAE mainland civil law transition. See the linked pinpoints in each result and the [regime catalogue](JURISDICTION.md). The example date is fictional. An EU route cannot settle national law, a US route cannot settle state law, and mainland UAE, DIFC and ADGM require separate analysis. Additional pinpoints always require fresh review.
