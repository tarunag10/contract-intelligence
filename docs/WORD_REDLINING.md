# Word redlining

Install `python3 -m pip install -r requirements.txt` in an approved environment, then run:

```
python3 -m contract_intelligence word-redline /private/baseline.docx /private/revised.docx /private/redline.docx
```

The output contains native WordprocessingML insertion and deletion revisions. The present implementation deliberately supports **one unformatted, plain-text paragraph per DOCX**, with identical non-text package contents and layout. It rejects tables, paragraph/run formatting, links, existing revisions, notes, comments, images, embedded objects, headers, footers and signed files. It does not convert PDF, align clauses, compare metadata or support general multi-paragraph contracts. Unsupported files must be compared using an approved Word-capable tool. It does not overwrite sources or an existing output.

The tool compares exactly the supported paragraph text; section and non-text package content must match and are copied from the baseline. Core properties are retained from the baseline. The output's revisions are attributed to Contract Intelligence and use the runtime UTC date. It does not carry over the revised file's core properties. Revision XML is structurally tested by reconstructing accepted and rejected text; **opening and accepting/rejecting revisions in Microsoft Word has not yet been verified**. Review both original documents and the output in Word before relying on it; no automated comparison is a legal review.

Implementation references: [Microsoft's revision examples](https://learn.microsoft.com/en-us/office/open-xml/word/how-to-accept-all-revisions-in-a-word-processing-document) and [Word tracked changes](https://learn.microsoft.com/en-us/office/dev/add-ins/word/manage-tracked-changes). Real matter files must remain in approved private storage.
