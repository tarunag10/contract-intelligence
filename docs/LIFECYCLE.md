# Lifecycle workspace

Use the [local Python workspace](LOCAL_WORKSPACE.md) with synthetic records. Open **New lifecycle matter**. The example joins an execution register, two amendments, a closing checklist and a payment obligation. The editor contains the entire request. The separate review date overrides the JSON date in both preview and save. The stored revision records the resulting date. Preview is stateless. Saving records a snapshot including all supplied text, actors, hashes and results. Treat each exported JSON as plaintext.

## Walkthrough

1. Preview 16 May 2027. The proposal allowed 45 days for payment. Reported execution shortened this to 30. The March amendment changes the text to 21 days and the July change is outside the selected date. The register includes later entries for this retrospective exercise. It cannot establish what anyone knew in May.
2. Inspect the operative version, invoice receipt on 1 May and the manually supplied rule of 21 calendar days. This gives 22 May with a seven-day reminder on 15 May. Inspect the overdue insurance certificate separately. A visible date never overrides outstanding blockers.
3. Save the matter and open **Lifecycle dashboard**. Open the matter again. Under **Update evidence or assessment date**, select 20 July 2027. The 14-day wording now appears. The old clause anchor fails, so no fresh payment deadline is displayed. Resolve which terms govern the May invoice, including accrued rights and transitional terms, before re-entering anything. Never automatically apply the July rule to the May invoice.
4. Save the blocked snapshot and open revision 1. Verify the earlier wording, dates and record digest. To correct a record, open the latest revision and append another. A concurrent edit returns a conflict. Reopen and compare manually. No deletion or overwrite is provided in this workflow.
5. Run **Obligation dates** separately for month-end renewal and business-day examples. Use **Closing conditions** for dependencies, late evidence and potential waivers. Use **Execution history** for a signed-text comparison without the combined workflow.

## Data and boundaries

The installed CLI and standalone Python archive support lifecycle, executed, closing and obligations. Pass each a file containing `{"action":"example"}` to produce the editable request, then pass the request back. A blocked result returns exit code 1 with a report. The supplied lifecycle and closing exercises intentionally block. Keep these files outside Git.

- [Execution](EXECUTED.md) uses instruments and execution. Each source version and material change must be declared. Failed replay withholds the operative instrument and all dependent calculations. No signature authentication is performed.
- [Obligations](OBLIGATIONS.md) cite the operative ID, version and a unique clause quote together with an applied execution statement. Include an exact copy of the register in evidence, plus any invoice, completion or calendar facts. Verify the offset, time zone, service method, holiday data and counting rules independently. A quote cannot prove the entered number implements the clause.
- [Closing](CLOSING.md) uses conditions and evidence. The combined workflow expects an effective instrument and at least one obligation. Use the separate checklist before execution. Conditions have separate evidence and cannot trigger an external action.
- Use [workspace access controls](WORKSPACE_ADMIN.md). Named editors may append only within their grant. Creation requires an unscoped editor, owner or admin. Viewers can read accessible records. Hiding download controls cannot prevent copying visible information. The dashboard lists only accessible lifecycle matters, leaving services negotiations in the matter list. Each row shows the saved assessment date. No background polling, scheduling or reminders run.

The local store preserves a revision chain. It cannot prove authenticity against a privileged administrator, prevent omission of real instruments, or establish legal readiness. Recheck amended obligations and update the dashboard manually. The service never signs, waives, pays, serves notices or releases a closing.
