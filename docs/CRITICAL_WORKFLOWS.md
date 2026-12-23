# Local drafting and verification workflows

Use a trusted source archive or checkout and fictional inputs only. The [offline installer](INSTALL_WORKSPACE.md) builds the Python application for POSIX. The portable HTML edition is separate. Read the [native Word controls](NATIVE_WORD.md) before handling tracked changes.

## Draft to comparison

1. Under **Precedent library** choose a [form module](PRECEDENTS.md), perspective and starting values. Confirm each party and the transaction facts. These are short drafting components. A catalogue ID does not establish a full agreement, schedules, signature formalities or a legal opinion. Check the more detailed [transaction exercises](TRANSACTION_DRAFTS.md) for comparable items.
2. Under **Clause bank** search for “Source escrow”. Compare the common wording with each party's rider and the evidence trigger. Confirm the deposited materials can build, how often the deposit must change, allowed use on release, escrow agent fees and continuity after insolvency. A single sentence cannot resolve all these questions.
3. Select **Compare with a document**, upload a supported fictional DOCX, inspect the inventory and select a specific location. **Stage clause at selected location** copies that line and stages the chosen position. Review the entire proposed substitution first. Replace any conflicting defined terms and preserve additional duties manually. Nothing is saved against the source. Preview, inspect the delta, then save both drafts and the evidence record. Keep the original and compare accepted and rejected versions in desktop Word.
4. In **Commercial review**, clear the fictional cap amounts for an unrelated exercise. Try the following two documents with their IDs in the expected list. Compare the supplier and customer results.

| Instrument | Text |
|---|---|
| MSA | 8.1 The Customer shall pay undisputed invoices within 30 calendar days after receipt of an invoice. |
| Order | 4.2 The Customer shall pay undisputed invoices within 10 calendar days after receipt of an invoice. |

The timing check flags a 20-day difference, reports the stricter candidate and withholds drafting. Verify whether the order validly overrides the master and whether both cover the same invoices. For a buyer, preserve the right to dispute charges and seek one period from receipt of a valid invoice. For a supplier, align payment timing with suspension and interest after notice. Review the working capital impact of the shorter period before agreeing a concession.

The checker models five constrained sentence patterns in contract_intelligence/term_logic.py. It compares like units and named actors, with different direction for advance non-renewal notice. An apparent match can concern different obligations. Free-form synonyms, exceptions, calendar definitions and effective legal priority require review. An unmatched unit is never cleared.

## Monitoring public reference changes

From a trusted checkout, the following command runs a one-off transport check. By default it makes no requests. The explicit network flag sends requests only to the fixed public research links. No client data, local contract or credential is required.

~~~sh
python3 -m contract_intelligence.official_watch england-wales singapore india european-union us-federal us-new-york uae-mainland difc --allow-network
~~~

The command returns 1 for unreviewed, missing or changed material and 0 only for matching reviewed byte fingerprints. Redirects, incomplete responses and unsupported bodies remain unavailable. Provider page templates, dynamic content and challenge pages can cause misleading results. Treat every digest as transport evidence only.

Before repeating the check, independently inspect the official pages and operative texts, translations, commencement, amendment history, point-in-time status and scope. Preserve approved observations separately in a private JSON object mapping each source ID to its observed fingerprint. Use the same selection with --baseline pointing to that object. Do not adopt candidate pins automatically. A repeated run never updates guidance. Compare the impact list, obtain fresh review records and use the [source monitor](SOURCE_MONITOR.md) to reconcile changes. Keep separate observation records for additional pinpoints.

The separate repository source-watch workflow has its own scope. No new recurring service or automatic legal update is enabled. In particular, a redirect from a legislation link to a homepage or a rate-limited DIFC response supplies no operative law.

## Independent review

The [private evaluation protocol](COUNSEL_EVAL.md) describes the blind panel, including disagreement resolution, performance measurements and the three-arm comparison. All identities and case material stay outside Git. No technical check establishes professional quality, legal currency, authority or permission to distribute.
