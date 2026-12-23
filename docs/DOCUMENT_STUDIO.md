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
- A unique whitespace-normalised match is evidence for inspection only. The software never changes a number, resolves conflicting facts or authenticates the supplied source. Only a unique exact match with the original byte digest permits a replacement. New text must be nonblank, printable and at most 2,000 characters on one line. No batch substitution.
- For TXT, provide printable UTF-8 with ordinary line endings or tabs. Locators are lines. A replacement preserves bytes outside the selection. The comparison identifies the exact changed line even when adjacent lines repeat.
- For DOCX, install lxml. Locators enumerate body paragraphs, including table cells in document order. Text must fit one run to edit. A cross-run quote can still be checked. The native [Word engine](WORD_REDLINING.md) retains its narrow structural limits. External relationships and unsupported package content are refused. The clean and tracked copies preserve other parts, which may contain sensitive metadata. Headers, footers and other unexamined parts are outside the evidence search. Compare both views manually in the intended editor.
- For PDF, install pypdf. Locators are physical pages. Only the text layer is checked. Blank or failed pages add blockers even if a separate page matches. No OCR, PDF rewriting or inferred page text. Check rendered pages for omissions and order.

## Interpreting a response

`units` always describes the original inventory. `sha256` and `clean_sha256` refer to actual file bytes. Comparison hashes refer to extracted text. `matches` lists matching unit locators. `quote_status` is one of `not_requested`, `matched_exact`, `matched_normalized`, `ambiguous` and `missing`. A blocked response contains reasons and no edited files. Malformed payloads and unsupported document structures can raise a validation error before a result is produced. Successful edits return `comparison` and base64 `clean`. DOCX edits also return a native base64 `redline`. These are private working copies, never approved external material. The software does not establish completeness or legal correctness.

Run `python -m unittest discover -s tests -p test_document_studio.py -v` with the development dependencies installed.
