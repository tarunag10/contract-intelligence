# Private custom forms

The local `custom` command accepts one JSON file containing exactly `blueprint` and `answers`. It returns a plain-text working preview and review metadata. A private blueprint does not enter the built-in form catalogue. Treat both the preview and the input as sensitive data. Never run shell text or render HTML supplied in either.

```json
{
  "blueprint": {
    "id": "sample_export",
    "title": "Test data export schedule",
    "fields": [
      {"id": "provider", "type": "text"},
      {"id": "training", "type": "boolean"},
      {"id": "deadline", "type": "date"}
    ],
    "clauses": [
      {"id": "support", "when": {"field": "training", "equals": true}, "text": "{provider} shall conduct one training session."},
      {"id": "delivery", "text": "{provider} shall supply the test data in CSV format by {deadline}."},
      {"id": "check", "text": "The recipient shall reconcile the export under clause {ref:delivery} against the test records."}
    ]
  },
  "answers": {"provider": "Example Supplier", "training": false, "deadline": "2027-01-31"}
}
```

With training false the delivery clause is numbered 1. Changing training to true inserts the support clause and updates the reference to 2. Removing training instead leaves an unresolved condition and blocks completeness. Preview numbering may change after missing answers are supplied. Recheck every linked term before use.

## Authoring rules

- Identifiers start with a lower-case ASCII letter and contain up to 40 lower-case letters, digits and underscores. Keep IDs unique within the field and clause lists. The title is a single line of up to 120 characters.
- Declare at most 64 fields. Types are text (1–300 printable characters), integer (1–1,000,000,000), date (valid YYYY-MM-DD) and boolean (JSON true or false, rendered as yes or no). Use ordinary words for currencies and units. Omitted, null and empty answers count as missing.
- Provide 1–100 clauses with unique IDs and one line of up to 2,000 characters each. Use up to 24 tokens per clause. Literal braces, angle brackets and square brackets are reserved. There are no executable expressions, file imports, dynamic attributes, loops or remote calls. Literal prose remains unverified.
- A clause can have a single optional `when` object. Equality uses a typed value matching a declared field. A false condition excludes the clause. Missing values used solely in excluded clauses do not block rendering. Invalid syntax or supplied values still fail validation.
- Use `{field_id}` for substitution and `{ref:clause_id}` for the final number of another clause. References can point forward or back. They do not copy or recursively evaluate text. Unknown IDs and self-references are invalid. Excluded targets leave visible unresolved markers and blockers. Hard-coded references are not checked.
- Output is limited to 100,000 characters. The SHA-256 values identify the rendered UTF-8 text and the canonicalised blueprint. They do not establish legal validity, provenance or approval. No external action is authorised.

Use `from contract_intelligence.custom_form import compile_custom, example` and `compile_custom(example())` for a second fictional example. Run `python -m unittest discover -s tests -p test_custom_form.py -v` for the compiler tests.
