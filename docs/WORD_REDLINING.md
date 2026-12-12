# Word redlining

Install `python3 -m pip install -r requirements.txt` in an approved environment, then run:

```
python3 -m contract_intelligence word-redline /private/baseline.docx /private/revised.docx /private/redline.docx
```

The output uses native WordprocessingML insertion and deletion revisions. The tool supports text changes in matching paragraph and table structures, including changed run boundaries and per-run formatting. Unchanged text must retain the same run properties. Both files must have identical non-text package content and matching remaining document markup. Paragraphs longer than 4,000 characters are rejected to limit comparison cost.

The tool is deliberately fail-closed. It rejects added or removed paragraphs, changed paragraph or table formatting, formatting changes to unchanged text, existing revisions, fields, links, content controls, headers, footers, notes, comments, media, embedded objects and signed files. It does not support general Word contracts or all Word features. For unsupported documents use an approved Word-capable comparison tool and inspect its output against both originals.

The tool cannot convert PDFs, identify moved clauses semantically or compare core properties. It never overwrites source or existing output files. It copies other package components and core properties from the baseline; revisions are attributed to Contract Intelligence using the runtime UTC date.

Automated tests reconstruct accepted and rejected text from revision XML for multi-paragraph, table and run-boundary examples, check run formatting and refusal cases. **Opening the output and accepting and rejecting revisions in Microsoft Word has not yet been verified.** Inspect the originals and output in Word before relying on it; this tool does not perform a legal review.

See [Microsoft's revision guidance](https://learn.microsoft.com/en-us/office/open-xml/word/how-to-accept-all-revisions-in-a-word-processing-document). Keep real matter files in approved private storage.
