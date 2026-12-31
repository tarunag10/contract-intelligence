# M01 working drafts

The offline assembler produces ten linked plain-text documents for the [fictional services exercise](build/04-matters.md). Run from the checkout with Python 3.10 or later.

```python
from contract_intelligence.services_pack import assemble_pack

pack = assemble_pack({
    "customer": "Northstar Sample Customer",
    "supplier": "Lantern Sample Supplier",
    "start_date": "2027-01-01",
    "monthly_fee_gbp": 10000,
    "term_months": 12,
})
print(pack["MSA"])
print(pack["SLA"])
```

The function returns a new dictionary of strings. It performs no file writes or network calls. Supply exactly the five fields shown. Names must be distinct single-line labels up to 120 characters starting with a letter or digit, containing a letter and only simple punctuation. Use a valid ISO calendar date, whole GBP from 1 to 1,000,000,000 and 1 to 120 whole months. Invalid inputs raise `ValueError`. Bounds are implementation limits.

The MSA incorporates the SLA, SOW, NDA, SAAS, DPA, SECURITY, PRICE, CHANGE and EXIT documents. The monthly fee sits in PRICE. Change MSA 8.1 on a copy and inspect the related-claims provision in MSA 8.2 and credit treatment in SLA 2.2. Remove SLA to exercise missing-schedule detection. A fee payable in advance does not establish actual payment.

These compact drafts contain fixed fictional terms, including 99.5% availability, credit levels and exit deadlines. Only the five inputs vary. Review scope, security, data flows, pricing, liability exceptions, priority and deadlines independently. Notice addresses, applicable law, dispute resolution, execution requirements and jurisdiction-specific terms still need instructions and legal review. The example cannot establish legal completeness or authority to sign.

Run `python -m unittest discover -s tests -p 'test_services_pack.py' -v` for the assembler tests.
