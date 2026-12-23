# Independent Word handover check

Run this local check on the original DOCX, the intended clean DOCX and the tracked copy. Establish both controls independently and freeze their hashes before receiving the tracked document. Supplying an incorrect clean control can make an unauthorised edit appear correct.

```python
from base64 import b64encode
from pathlib import Path
from contract_intelligence.word_check import verify

payload = {name: b64encode(Path(name + ".docx").read_bytes()).decode()
           for name in ("original", "clean", "tracked")}
report = verify(payload)
print(report["status"], report["blockers"])
```

The `word-check` request uses exactly those three JSON keys and canonical base64 strings. Keep the input JSON private. No URLs, uploaded filenames, model inference or desktop automation are needed. Install lxml for the Python checks.

## Evidence

The implementation parses the submitted tracked file independently of the redline writer. It reconstructs two views of supported text revisions. Accepting insertions and dropping deletions must reproduce the intended clean control. Restoring deletions and dropping insertions must reproduce the original. Both checks preserve paragraph order, table structure, run properties and text including boundary spaces. Equivalent adjacent runs can split or merge. The original and tracked packages must have identical ancillary parts, including relationships, styles, headers, footers and core metadata. A clean control may differ in core properties only, apart from its edited main text.

A report contains the three original byte hashes, comparison booleans, revision count and changed body paragraph numbers, including paragraphs inside tables. Status `ok` means these checks passed on the three supplied inputs. Blockers include missing revisions, a changed ancillary part, differing projected text or formatting, redundant revision-only paragraphs, and malformed or unsupported DOCX. A malformed request or oversized upload is refused before comparison. A failed parse may leave counts at zero and comparison flags false.

## Limits

- Maximum 700 KiB per file, 256 package entries, 10,000,000 uncompressed bytes per package, 2,000,000 main XML bytes, 40,000 XML elements, 2,000 body paragraphs and 4,000 visible characters per paragraph in each projection. Only standard stored or deflated DOCX packages are accepted.
- Use the [bounded Word subset](WORD_REDLINING.md) with plain text runs and direct paragraph insertions and deletions of runs. The controls must be free of prior revisions. Paragraph insertion, move tracking, field updates, structural changes, comments, signatures and macro documents are outside this workflow. Word or another editor can rewrite unrelated metadata or XML, leading to a conservative refusal.
- The status does not verify a signatory, revision author, chronology, exact editing gestures, permitted edit scope against instructions, legal approval or desktop rendering. Check the hashes against your private record, review the approved scope and inspect the files in the intended desktop application. See [desktop acceptance](WORD_ACCEPTANCE.md).

Offline regression: run `python -m unittest discover -s tests -p test_word_check.py -v`.
