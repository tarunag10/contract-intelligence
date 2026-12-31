# Local document studio

Use the `document` command with a private JSON file, or import the function below. The filename is a display label with a format extension. Supply the file bytes as standard base64, without a data URL prefix. No files are fetched by name or URL. The output contains sensitive original text and may include complete revised files. Keep both input and output outside Git and shared logs. Use synthetic fixtures for development.

```python
from base64 import b64encode, b64decode
from contract_intelligence.document_studio import document

source = b"1. Fees\r\n2. Pay within 30 days.\r\n"
upload = {"name": "example.txt", "content": b64encode(source).decode()}
inventory = document(upload)
check = document({**upload, "quote": "30 days", "locator": "line 2"})
assert check["quote_status"] == "matched_exact"
result = document({**upload, "sha256": inventory["sha256"], "quote": "30 days",
                   "locator": "line 2", "replacement": "45 days"})
assert result["status"] == "ok"
assert b64decode(result["clean"]) == source.replace(b"30 days", b"45 days")
```

## Scope and evidence

- Use one file up to 700 KiB, 2,000 extracted units and 200,000 extracted characters. A quote must fit one unit and contain 1–500 characters. Use the exact one-based locator returned by the inventory. Without a locator the search covers every extracted unit. Repeated hits, including overlapping matches, require narrower evidence.
- A unique whitespace-normalised match is evidence for inspection only. The software never changes a number, resolves conflicting facts or authenticates the supplied source. Only a unique exact match with the original byte digest permits a replacement. New text must be nonblank, printable and at most 2,000 characters on one line. Explicit batches are described below.
- For TXT, provide printable UTF-8 with ordinary line endings or tabs. Locators are lines. A replacement preserves bytes outside the selection. The comparison identifies the exact changed line even when adjacent lines repeat.
- For DOCX, install lxml. Locators enumerate body paragraphs, including table cells in document order. A replacement may span adjacent runs within one paragraph only if their run attributes and formatting properties match. A mixed-style quote can still be checked. The native [Word engine](WORD_REDLINING.md) retains its narrow structural limits. External relationships and unsupported package content are refused. The clean and tracked copies preserve other parts, which may contain sensitive metadata. Headers, footers and other unexamined parts are outside the evidence search. Compare both views manually in the intended editor.
- For PDF, install pypdf. Locators are physical pages. Only the text layer is checked. Blank or failed pages add blockers even if a separate page matches. No OCR, PDF rewriting or inferred page text. Check rendered pages for omissions and order.

## Several exact replacements

Use the original digest and 1–32 explicit edits in place of the top-level quote, locator and replacement. Each edit requires all three strings. For example, after the TXT example above:

```python
batch = document({**upload, "sha256": inventory["sha256"], "edits": [
    {"locator": "line 1", "quote": "Fees", "replacement": "Payment"},
    {"locator": "line 2", "quote": "30 days", "replacement": "45 days"}
]})
assert b64decode(batch["clean"]) == b"1. Payment\r\n2. Pay within 45 days.\r\n"
```

Every quote must resolve uniquely and exactly in its specified **original** unit. Use `paragraph 2` for the second Word body paragraph, counting table paragraphs in document order. Replacements never become search inputs for later edits. Multiple changes to one line are applied from right to left. The comparison shows one row per changed unit, and `edit_checks` records each requested locator and match status in input order. Always inspect the top-level blockers too.

A stale hash, overlap, duplicate, ambiguous target or unresolved quote withholds the entire batch. Invalid structure, incompatible Word formatting, cancelling edits or an unsupported comparison may raise a validation error. Neither partial files nor partial success are returned. The original file is never rewritten. For native revisions the engine checks unchanged text between selected ranges and compares only inside each range, so repeated neighbouring text cannot absorb another edit. Native Word application behaviour still requires manual verification.

## Interpreting a response

`units` always describes the original inventory. `sha256` and `clean_sha256` refer to actual file bytes. Comparison hashes refer to extracted text. `matches` lists matching unit locators. `quote_status` is one of `not_requested`, `matched_exact`, `matched_normalized`, `ambiguous` and `missing`. A blocked response contains reasons and no edited files. Malformed payloads and unsupported document structures can raise a validation error before a result is produced. Successful edits return `comparison` and base64 `clean`. DOCX edits also return a native base64 `redline`. These are private working copies, never approved external material. The software does not establish completeness or legal correctness.

Run `python -m unittest discover -s tests -p 'test_document*.py' -v` with the development dependencies installed.

## Verification before export

The document tool runs [both revision projections](WORD_CHECK.md) against the original and newly generated clean copy before releasing any Word replacement. The word_check report accompanies the result. A failed comparison withholds both files. This catches discrepancies between the writer and the checker's interpretation of supported markup. The generated clean document still requires separate review against drafting instructions. Use the standalone three-file check with an independently prepared clean control where available.
