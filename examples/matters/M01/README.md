# M01 · services negotiation lab

Northstar Sample Customer and Lantern Sample Supplier are fictional. This exercise demonstrates two proposed revisions of the same liability clause. It is an English-language example and includes no verified jurisdictional advice. All terms beyond the input fields are illustrative drafting choices, including the document hierarchy, service targets, remedies and periods. Do not use this exercise as an executable agreement.

## Run locally

From an authorised checkout with Python 3.10+ and a writable private directory outside the repository:

```sh
python -m contract_intelligence.cli services-workflow examples/matters/M01/request.json ../customer-pack
python -m contract_intelligence.cli services-workflow examples/matters/M01/supplier.json ../supplier-pack
python -m contract_intelligence.cli services-workflow examples/matters/M01/request.json ../customer-pack --check
python -m contract_intelligence.cli negotiate-cap examples/matters/M01/cap.json
```

Each new output directory must be absent and its parent must exist. Open review.html locally. The review files include internal negotiating positions and the document contents. Do not send these to counterparties. Read the operative drafts under drafts/ and compare proposal.txt with drafts/MSA.txt. Only clause 8.1 changes. For a fresh output add --word with the project's documents dependencies installed. This creates ten editable DOCX drafts, proposal.docx and redline.docx with native text revisions. Check both revisions in your editor before relying on them.

To build the standalone exercise, use `python tools/build_services_app.py ../Services.pyz`. Copy a request to the same private folder, then run `python Services.pyz request.json customer-pack` there. No model, web server, network, plugin, third-party package or checkout is required for text mode. The optional Word mode uses python-docx and lxml. The archive is limited to this workflow and includes the repository licence.

## Review the result

- Verify the payment evidence separately. The monthly amount, amounts actually paid and prior usage are independent inputs. The supplied example assumes one payment of GBP 10,000 and one GBP 80,000 claim. A GBP 60,000 floor would bring an additional GBP 50,000 inside the illustrative ceiling. This is not a prediction of recovery.
- Compare the customer's floor with the supplier's first-event measurement. In the customer's proposal clarify which measurement applies to unrelated events. In the supplier's proposal reconcile the global first event with the related-events rule in 8.2. Both sides need to review when service credits reduce damages under SLA 2.2. Instructions and approval remain outstanding.
- Validate governing law, forum, notices, data processing, security, IP, operational dates and local formalities separately. No automatic signatures, outbound communications or client decisions.
- The dependency engine checks selected explicit links in generated text, not every substantive interaction. A missing target or ambiguous reference requires review and withholds stand-alone proposal and Word outputs. The internal report retains the candidate for diagnosis.
- Run --check with the original trusted request. It regenerates and compares the expected UTF-8 text, HTML and JSON. Remove drafts/SLA.txt on a disposable copy to see a mismatch. It does not authenticate a request, inspect Word files or screen extra files. Exit 0 means the implemented checks passed, 1 identifies findings or mismatches and 2 indicates invalid input or a tool error. A clean check never authorises release.
