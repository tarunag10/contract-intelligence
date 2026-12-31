# Agreement packs

Ten bilateral business agreements extend the [171 drafting fragments](PRECEDENTS.md). Each includes a questionnaire, selectable negotiating positions, numbered terms, incorporated schedules, signature spaces and separate review notes. The samples use fictional business parties and England and Wales as editable starting values. They have no legal approval. Changing the governing law or court does not adapt the operative terms to that regime. Confirm mandatory rules, enforceability and signing formalities with qualified counsel.

| ID | Working agreement | Decisions to resolve |
|---|---|---|
| PRE-01 | Mutual NDA | Disclosures in each direction, access by affiliates, trade secret duration and aggregate exposure |
| PRE-02 | Unilateral NDA | Permitted testing, chain of custody, erasure and permitted retention |
| PRE-04 | Clean team | Team independence, information barriers, release thresholds and reconstruction risk |
| COM-01 | Master services | Order controls, named deliverable, acceptance by silence, IP and insurance |
| COM-02 | Supply of goods | Price reconciliation, title, delivery, inspection, traceability and withdrawal |
| COM-13 | Outsourcing | Transition gates, capacity, rollback, service credits, resilience and exit |
| TEC-01 | SaaS | Named or concurrent access, outage credits, persistent failure and data export |
| TEC-02 | On-premise software | Virtual or physical counting, test environments, remediation and maintenance |
| TEC-03 | Custom development | Prototype, release, acceptance, contributor rights, repository and handover |
| CON-02 | Corporate consultancy | Substitution, actual working arrangements, milestone fees, commissioned rights and exit |

## Use the installation-free browser

Open the repository's generated **OPEN.html** locally and choose **Agreement packs**. All ten agreements, 26 schedules, both represented parties and all commercial elections are available from the same catalogue as the Python workspace. Save a valid, complete draft request as JSON and reopen it locally after reviewing changes. Download text or structured printable HTML, print to PDF or save internal review notes separately. See [Portable studio](PORTABLE.md) for the browser/Python boundary: browser validation does not establish legal validity, certify a Word document, or authorise execution. Use full Python for authoritative software revalidation and the Word-specific checks.

## Use the workspace

1. Start the [local Python application](INSTALL_WORKSPACE.md). Select **Agreement packs**, choose an instrument and confirm the party represented. Start with an empty questionnaire or the labelled fictional terms. Changing the instrument or starting mode resets the exercise. Responses are processed locally and are not saved to matter history.
2. Choose the commercial options explicitly. Enter whole numbers in the units shown. Specific timeline, credit, price and cover checks are drafting assumptions in these examples. Resolve every blocker and review all terms even when the checks pass. In particular the proposed NDA cap is inactive if uncapped liability is selected.
3. Select **Run check**. Inspect the other side’s interests, fallback exchange, escalation triggers and all schedules. Save the drafting inputs and evidence record privately. The working text and Word copy omit these notes. The represented role changes the advice. The parties' proposed wording changes only through the answers and options.
4. For Word features install the documents dependencies in the same Python environment as the workspace, for example with `python3 -m pip install '.[documents]'` from a trusted checkout in a virtual environment. Select **Prepare clean Word draft**. An installation without Word dependencies can still generate text and JSON.
5. Choose **Use this draft as baseline**, then change a term. For example, switch the SaaS access metric from named to concurrent. Run the check again and choose **Prepare verified redline**. Inspect the listed changed sections. Download original, clean and tracked copies and the comparison evidence. Check account attribution, audit rights and the commercial price of concurrency separately. A role change alone creates no redline.
6. The engine regenerates the baseline from the request and checks the text digest. It rejects a stale baseline, a different form or unchanged text. Unsupported comparisons withhold all files. The verification projects accepted and rejected XML back to both generated controls. Perform [native Word checks](NATIVE_WORD.md) on trusted copies separately. No signature, acceptance or release is authorised.

## Run offline

From a private folder outside Git with the CLI installed, generate a request, a first draft and a comparison. Keep the supplied examples fictional.

~~~sh
printf '%s\n' '{"action":"example","form_id":"TEC-01"}' > sample.json
contract-intel agreement sample.json > first.json
contract-intel agreement first.json > report.json
python3 - <<'PY'
from copy import deepcopy
import json
from pathlib import Path
original = json.loads(Path("first.json").read_text())
revised = deepcopy(original)
revised["variants"]["metric"] = "concurrent"
report = json.loads(Path("report.json").read_text())
request = dict(action="compare", original=original, original_sha256=report["sha256"], draft=revised)
Path("comparison.json").write_text(json.dumps(request))
PY
contract-intel agreement comparison.json > compared.json
~~~

The word action takes one draft request under draft. The compare action takes the original request, its clean UTF-8 text SHA-256 and the revised draft request. Results include base64 files and separate binary hashes. Retain trusted controls independently. A checksum cannot establish identity or approval. Registry changes can invalidate a prior baseline. Reopen the original using its exact source revision if required.

## Generate all examples

From the checkout root in a Python environment with the documents dependencies run

~~~sh
python3 -I tools/build_agreement_examples.py "$HOME/agreement-examples.zip"
~~~

Choose a new output path. The ZIP contains original, revised clean and tracked DOCX files for every instrument plus a separate internal directory of comparison evidence and reproducible requests. The examples change only the first negotiating choice. The manifest covers the contents other than itself. The builder has no input contract parameter and only generates the supplied examples. Word timestamps can differ across runs.

## Assurance limits

Run `python -m unittest discover -s tests -p test_agreement.py` and the browser rehearsal in tools/check_workspace_browser.py with Playwright Chromium and document dependencies. Catalogue tests cover 80 choice combinations across both roles, missing answers, invalid dates, selected contradictory commercial terms and one Word comparison per instrument. Free-text answers can still contradict each other or the standard terms. Timing and exposure rules vary by template. Confirm party capacity, notices, taxes, exclusions, dependencies, data processing, applicable regulations and any additional schedules required for the actual transaction. The static HTML edition uses the same agreement templates and commercial rule expressions. Its browser-to-Python parity rehearsal covers all 160 role/election outputs, in addition to the existing studio forms; this is software parity only.
