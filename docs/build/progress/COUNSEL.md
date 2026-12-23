# Commercial and lifecycle delivery record

For subsequent changes see [guided drafting and verification](../../CRITICAL_WORKFLOWS.md). The entries below describe the initial implementation.

This is a partial implementation of the [programme](../01-queue.md). Use the local Python workspace for the following features. The static HTML edition and installed host integrations have different capabilities. The package version alone does not identify these changes. Record the Git revision and the built archive digest when testing.

| Work | Implemented locally | Remaining before broader use |
|---|---|---|
| B03–07, B10 | [Commercial review](../../COUNSEL.md) with 45 candidate families, customer and supplier roles, exact source spans, cross-clause issues, proposed wording and manual escalation. | Broader transaction roles, semantic coverage beyond lexical rules, mandate-specific options, independent review and exact redline acceptance. Compound duties need manual analysis. |
| B08–09, B23 | [Five transaction exercises](../../TRANSACTION_DRAFTS.md) with negotiating variants supplement the 16 studio forms. | Reconcile overlapping catalogue entries before counting coverage. Complete and validate the remaining [form specifications](../03-forms.md) and linked schedules individually. |
| B11, B18 | [OCR comparison](../../PAGE_CHECK.md) withholds disputed text. [Exposure model](../../EXPOSURE.md) checks a bounded set of arithmetic assumptions in Python and Lean. | Native Word accept and reject testing, more complex source layouts, calendar and legal-rule exceptions. No theorem establishes legal interpretation. |
| B02, B19–20 | [40 public regression cases](../../COUNSEL_EVAL.md) including the pilot and a private blind comparison protocol. | Collect independent matched outputs, adjudicate scores privately and run clean host and signed distribution checks. A public test pass cannot establish comparative quality. |
| B15–17, B21 | [19 research routes](../../JURISDICTION.md), per-record review and [batch drift assessment](../../SOURCE_MONITOR.md). Missing and stale records need investigation. | Maintain independently sourced, reviewed local rules, amendments and transitions. Verify candidate impacts before releasing any changed advice. No continuous monitoring is enabled. |
| B13–14, B22 | [Execution intake](../../EXECUTION_INTAKE.md), [amendment replay](../../EXECUTED.md), [obligations](../../OBLIGATIONS.md), [closing](../../CLOSING.md) and a [local portfolio](../../LIFECYCLE.md) with scoped access and saved history. | Independent verification of executed originals, accrued rights and interpretation, file retention, multi-instrument portfolios and operational reminders. |
| B24–25 | Local loopback only. | Hosted tenancy, identity provider integration, security testing, supported installers and Office integration remain separate gates. |

## Reproduce

Start with the [workspace runbook](../../LOCAL_WORKSPACE.md) and a private temporary folder. Use only fictional examples. Run the following checks from the checkout in an environment with test dependencies including python-docx, lxml and Playwright Chromium. Use the browser script's optional --browser argument for a local Chromium executable.

```sh
python tools/check_release_docs.py
python tools/sync_reference_bundle.py --check
python -m unittest discover -s tests
python tools/check_workspace_browser.py
python tools/check_portable_browser.py
```

Run the separate [formal and parity checks](../../EXPOSURE.md). Install a non-editable wheel in a clean virtual environment and run contract-intel validate --reference-bundle outside the checkout with PYTHONPATH unset. Compare the package references with the checked source. Re-test the full application and the portable edition independently.

The initial commercial merge was ecc66f6. The first lifecycle merge was 4aeb193. GitHub checks, CodeQL and formal verification passed on both pull requests. Re-run them for later revisions. No deployment, signature, professional approval, private evaluation or plugin update follows from this record.
