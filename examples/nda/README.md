# Fictional NDA proof of work and evidence walkthrough

All files here are synthetic and fictional. They contain no client data.

## Complete one-command proof of work

The complete synthetic NDA bundle contains two agreement versions, Schedule 1 (notices), the recipient brief, the discloser counterproposal and the intake manifest:

- `nda-v1.txt` — complete fictional NDA, version 1.
- `nda-v2.txt` — proposed version 2 with two draft edits.
- `schedule-1-notices.txt` — notices schedule referenced by clause 12.1.
- `recipient-brief.json` — supplied recipient issues, proposed edits and pending decisions.
- `discloser-counterproposal.json` — supplied open counterproposals.
- `workflow-input.json` — manifest with relative paths and expected SHA-256 hashes.
- `nda-v3.txt` — returned fictional version 3, with clause 5.2 changed from 30 to 60 days.
- `recipient-brief-v3.json` — supplied version 3 analysis with one new issue (`I3`) and edit (`C3`).
- `discloser-counterproposal-v3.json` — empty version 3 discloser response list.
- `workflow-input-rereview.json` — re-review manifest with version 2 as baseline and version 3 as proposed.

Run the connected workflow into a new private folder:

```sh
python3 -m contract_intelligence.cli nda-workflow examples/nda/workflow-input.json /tmp/nda-workflow-output
```

The command generates the inventory, computed checks, cited issue register, verified draft edits, comparison, unresolved decisions, local review payload and preview, draft memo and handover. It keeps supplied analysis separate from computed checks, refuses to overwrite output, and does not modify the source files. See [the NDA workflow walkthrough](../../docs/NDA_WORKFLOW.md) for actual results, output files and missing-schedule and changed-source variants.

The workflow is draft-only. It never signs, sends, serves, files, terminates, waives, admits, settles, pays or approves anything. A qualified solicitor remains responsible, and current law must be checked at point of use.

## Re-review a returned version

After recording local draft review decisions for the first run, re-review the returned version 3 against version 2 in a new private folder:

```sh
python3 -m contract_intelligence.cli nda-workflow \
  examples/nda/workflow-input-rereview.json /tmp/nda-rereview-output \
  --previous-run /tmp/nda-workflow-output \
  --review-record /tmp/nda-workflow-output/review-record-I1.json \
  --review-record /tmp/nda-workflow-output/review-record-I2.json
```

The version 2 baseline must match the earlier proposed version hash. Unchanged issues and local review decisions carry forward. Changed clauses reopen for fresh human review. The extra `rereview.json` records the lineage, reasons and carried or reopened decisions. See [the NDA workflow walkthrough](../../docs/NDA_WORKFLOW.md) for the exact results and limits.

## Partial negative control

The original partial example is retained as a negative control. It is an invented excerpt, not a complete NDA or reviewed precedent. The recipient is considering a proposed supply relationship; the jurisdiction and Schedule 1 are not provided. The supplied hash is a placeholder and the extraction is manually constructed. It does not represent an actual source file or extraction run.

1. Inventory the actual authorised pack using `inspect-pack` and record missing schedules. Extract each PDF using `extract-pdf` in an approved private environment. Inspect every source page; OCR requires a separate decision.
2. Record source IDs, versions, page counts and hashes; record each issue with an exact quote, its `document_id` and `page`, and the related proposed change and decision. `trace.json` illustrates the format.
3. Place extraction reports in a JSON list, as in `extractions.json`, and run:

   ```sh
   python3 -m contract_intelligence check-extracted-evidence examples/nda/trace.json examples/nda/extractions.json
   ```

   The checker reports that the two quotations match the supplied text, while the partial coverage, open issues and pending decisions remain blockers. Exit code 1 is expected. It compares user-supplied data; it does not open the original PDF or authenticate either record. Do not copy the placeholder hash into a real matter.
4. **I1:** The recipient may seek an exclusion for public information, subject to instructions and an assessment of the source and reason for public availability. **I2:** Immediate deletion of all backups may be operationally difficult; ask how the recipient's systems and retention obligations work. Both are negotiating questions, not conclusions on applicable law. Obtain the governing law and missing notices schedule.
5. Record authorised positions and revised wording, compare the two versions with the [Word tool](../../docs/WORD_REDLINING.md) if supported, inspect both originals and the output, and record decisions before execution. Neither a text match nor a generated redline constitutes approval or legal advice.

The [NDA playbook](../../knowledge/playbooks/NDA.md) contains the wider review topics. This demonstration does not assess them all or establish that an agent ran.
