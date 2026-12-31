# Native text and OCR reconciliation

Run the local `page-check` command with a private JSON input or use the Python example. The command compares two supplied sets of page readings. It makes no network request and does not itself run OCR.

```python
from contract_intelligence.page_reconcile import reconcile

request = reconcile({"action": "example"})
result = reconcile(request)
assert result["status"] == "blocked"
assert "Sample-MSA-v1, p.2: negation_mismatch" in result["blockers"]
```

The sample uses a fictional source digest. In an actual authorised review, confirm that both extraction records refer to the same immutable source bytes, document ID and total physical page count. Use the existing PDF extraction and OCR batch reconciliation checks before preparing this input. A single digest in this request cannot prove either reading came from that source. Keep original files and evidence private.

- Supply the exact fields document_id, source_sha256, page_count, native and ocr. Use a short ASCII identifier and lower-case SHA-256. Count physical pages 1–500 from the original, including blanks. Never infer total coverage from the last page returned.
- Native rows contain page and text. OCR rows also require confidence, a supplied page-level percentage from 0 to 100 or null when unavailable. Do not invent a score from Tesseract text output or silently treat unknown as zero. At most one row per page and source. Limits are 50,000 characters per reading and 500,000 combined.
- Missing, blank, replacement-character, unknown-confidence, below-90 and conflicting readings require human investigation. The threshold is an illustrative triage policy, not a calibrated probability of accuracy. A high score never overrides contradictory text.
- Comparison collapses whitespace only. Differences in letters, punctuation and numbers block agreement. Additional diagnostics compare ordered number tokens, common currency codes and symbols, and selected English negation words. They are heuristics. Moving a negation can change meaning without changing the negation token list. A general text mismatch still blocks the reading.
- Page locators and raw text hashes allow comparison with retained extraction records. The report withholds authoritative text even when all readings agree. Check the original image, tables, signatures, handwriting, diagrams, numbering and omitted content. Matching incomplete extractions cannot certify completeness.

Run `python -m unittest discover -s tests -p test_page_reconcile.py -v` for offline controls.
