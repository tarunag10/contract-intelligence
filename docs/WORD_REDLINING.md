# Word redlining

Install `python3 -m pip install -r requirements.txt` in an approved environment, then run:

```
python3 -m contract_intelligence word-redline /private/baseline.docx /private/revised.docx /private/redline.docx
```

The output uses native WordprocessingML insertion and deletion revisions. The tool supports text edits in **matching paragraph and run structures**, including matching table layouts and unchanged run formatting. It requires all non-text package content and the remaining document markup to match. This is deliberately fail-closed: it rejects added or removed paragraphs, altered formatting or run structure, existing revisions, fields, content controls, hyperlinks, headers, footers, notes, comments, media, embedded objects and signed files. It does not preserve or compare changes to these features, and it is not a general Word comparison engine.

For unsupported documents use an approved Word-capable comparison tool and inspect its output against both originals. The tool cannot convert PDFs, identify moved clauses semantically, or compare core properties. It never overwrites source or existing output files. It copies other package components and core properties from the baseline; it attributes revisions to Contract Intelligence using the runtime UTC date.

Automated tests reconstruct accepted and rejected text from revision XML for multi-paragraph and table examples, test run formatting preservation and check refusal cases. **Opening the output and accepting and rejecting revisions in Microsoft Word has not yet been verified.** The tools cannot establish legal or commercial impact; qualified human review and source inspection are required.

See [Microsoft's revision guidance](https://learn.microsoft.com/en-us/office/open-xml/word/how-to-accept-all-revisions-in-a-word-processing-document). Keep real matter files in approved private storage.
