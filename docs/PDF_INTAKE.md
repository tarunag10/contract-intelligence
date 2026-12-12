# PDF intake and source review

The optional local `extract-pdf` utility uses [pypdf](https://pypdf.readthedocs.io/en/stable/user/extract-text.html) to extract a PDF's existing text layer page by page. It records a document ID, SHA-256 of the exact source bytes, page numbers, extraction status and unverified text. It performs no network requests and does not modify the source.

Install `python3 -m pip install -r requirements-pdf.txt` in an approved environment. `pypdf` is a separately installed BSD-3-Clause dependency; no third-party source code is bundled here. Use approved private paths:

```sh
python3 -m contract_intelligence extract-pdf /approved/private/source.pdf /approved/private/extracted.json --document-id D1
```

The output contains potentially privileged contract text. It is created exclusively with requested mode `0600` subject to the operating system and filesystem; existing files and the source are never overwritten. Do not place actual contracts or extracted text in this public repository. Use an approved encrypted private workspace and follow retention, privilege and access controls.

## Review and limitations

- **All pages require inspection.** Extracted text may omit, reorder or misread text and cannot establish authenticity, signature validity, page completeness, table structure or legal meaning. Retain original documents and cite document ID and actual page number.
- **No OCR.** An empty result can be a blank page, image-only scan, a defective text layer or extraction failure. A non-empty result can still miss text or figures. Use a separately approved OCR workflow where needed and compare it against the original page; do not treat OCR output as verified evidence.
- **Conservative limits.** The input limit is 50 MiB, the page limit 500, and pages with content streams larger than 5 MiB after decoding are flagged and skipped. These are resource controls, not security guarantees; decoding itself can consume substantial memory. Process unknown or hostile files only in an appropriately isolated environment with time and memory limits. See [pypdf's extraction notes](https://pypdf.readthedocs.io/en/stable/user/extract-text.html).
- **Encrypted PDFs** require an authorised unlocked copy. Extraction failures and oversized or empty pages remain outstanding, not completed reviews. A clean command exit does not mean all pages contain reliable text.
- Extracted text and human corrections are derivatives. Record the original hash, version, method, per-page quality and reviewer separately; never replace the source with the extracted version or infer contract approval.

The tool does not connect to a document-management service, run OCR, assemble indexed bundles, convert DOCX/ODT, or publish files. Those remain separate workflows requiring their own integration and checks.
