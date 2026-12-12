# Validation and limits

Run `python3 -m unittest discover -s tests -v` from the repository root. Run `python3 -m contract_intelligence validate examples/review.json` for a fictional review record; validation reports missing structural evidence, not legal quality or approval. Run `python3 -m contract_intelligence redline examples/baseline.txt examples/revised.txt /approved/private/comparison.html` for an escaped plain-text HTML comparison. Use an output path that does not exist; never store real matter data in this public repository.

Checks are deterministic and offline. They do not read PDF/DOCX, perform OCR, establish source authenticity, validate legal conclusions, inspect signature authority, generate general Word tracked changes or guarantee full-document coverage. Human source checks, document inspection and legal sign-off remain necessary. Platform discovery and real legal-user evaluation must be performed in each target host separately.

The restricted DOCX generator and its limitations are described in [Word redlining](WORD_REDLINING.md). Its tests require `python-docx` as a test-only dependency. XML reconstruction checks are not a Microsoft Word interoperability test.
