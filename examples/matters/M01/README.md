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

## Reconcile a supplier counterproposal

The round exercise starts with the original ten documents (v1) and the customer proposal (v2) generated from request.json. It takes the full supplier counter (v3) from counter.json and a separate [decision history](../../../docs/ROUND_DECISIONS.md). It never infers acceptance from a counterparty edit.

From the repository root, use new private output directories. The first command deliberately returns exit 1 and writes the review. The second returns 0 for a draft requiring human review. Invalid input and tool errors return 2.

```sh
python -m contract_intelligence.cli services-rounds examples/matters/M01/request.json examples/matters/M01/counter.json ../pending --decisions examples/matters/M01/pending.json
python -m contract_intelligence.cli services-rounds examples/matters/M01/request.json examples/matters/M01/counter.json ../reviewed --decisions examples/matters/M01/decisions.json --word
```

For the standalone runner, place the four JSON files alongside Services.pyz and run these commands. Word export is optional and requires the same document dependencies as the first exercise.

```sh
python Services.pyz request.json pending --counter counter.json --decisions pending.json
python Services.pyz request.json reviewed --counter counter.json --decisions decisions.json
```

1. Open internal/review.html and compare the three rounds. The supplier removes the GBP 60,000 minimum, fixes the fee period by the first event and independently proposes exclusive credits. Check SLA 3.1, MSA 6.1, 8.2 and the precedence clause 1.4. The review flags a possible interaction. It cannot determine the legal outcome.
2. Read internal/review.json for the source versions, document hashes, exact pairwise differences, internal decisions and scope checks. These files include sensitive internal data in any private adaptation. A changed document or input changes the snapshot and requires fresh review. The supplied history is evidence of a stated choice only. The tool does not authenticate reviewers or protect against rewriting the whole history.
3. The pending history rejects the counter on liability and seeks instructions on the remedy. Neither action selects replacement text. The reviewed history explicitly supersedes both rows, choosing customer 8.1 and original SLA 2.2. Only the two listed units may vary. An unresolved conflict, unfamiliar selected wording, layout drift, unexpected edit or missing document withholds v4. Unchanged supplied terms outside those units remain unassessed.
4. With --word the word/ folder contains native comparisons for changed MSA and SLA pairs where the layout is supported. A blocked case may still produce comparison files. Only a resolved draft includes v4/ and clean v4 Word versions. Internal redlines contain superseded text. Inspect every document and its metadata before any possible use.

This is a fixed-format simulation using numbered text lines, LF endings and exact known variants. It cannot import arbitrary Word negotiations, classify paraphrased remedies reliably, establish enforceability, authenticate signatures, send files or approve a transaction. Keep the trusted customer request, counterparty text and decision records separate.
