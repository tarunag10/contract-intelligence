# Offline obligation calendar

This date worksheet records proposed deadlines for human review. It does not schedule reminders, send notices, authorise payment, identify the governing version or authenticate execution or completion. The caller supplies all contractual interpretations, owners, calendars and relevant events.

## Run the fictional example

```python
from contract_intelligence.obligations import calculate

request = calculate({"action": "example"})
report = calculate(request)
for row in report["rows"]:
    print(row["id"], row["state"], row["due_date"], row["blockers"])
```

The example as of 25 January 2028 contains three fictional items.

- R1 renews on 29 February 2028. Subtracting 30 calendar days gives 30 January and a seven-day internal lead gives 23 January. The manual review prompt is due. The notice date remains a Sunday. No business-day adjustment is implied.
- P1 counts one business day after Friday 28 January. The explicit sample calendar excludes the weekend and Monday 31 January, giving 1 February. The holiday is fictional.
- I1 has a separate certificate log entry dated 10 January. It is marked completion_recorded. A reviewer must check that performance actually occurred.

## Request

Use action review, a calendar date as_of in YYYY-MM-DD format, documents and obligations. Each document has id, version and text. Supply a single current version per document ID. Rebuild the input from the controlling materials after amendment. Preserve earlier inputs and outputs privately for historical review. The reader accepts up to 100 documents totalling two million characters and 500 obligations.

Each obligation needs a unique id, title, owner, source, execution_source, trigger date, basis, offset and reminder_days. Anchors are objects containing id, version and quote. An exact quotation of 1–500 characters must occur once in the cited version. Returned references include zero-based character offsets with exclusive end and the SHA-256 of the supplied UTF-8 text. The execution reference must be distinct from the clause. Supply a separate trigger_source if the event date does not appear in the clause itself. Include the exact ISO date in the cited trigger evidence.

Optional completion is an object with date and source. The dated evidence must be separate from the clause, execution and trigger references. Future completion and ordinary performance before the trigger are blocked. Advance notice can precede the renewal anchor. The optional after_due flag compares the recorded date with the calculated deadline only. A linked document alone cannot mark an obligation complete.

## Arithmetic

- calendar counts ordinary days after the trigger. A zero offset returns the trigger itself.
- business-days counts eligible days after the trigger. Supply calendar containing calendar_id, verified set to true, verified_on, valid_from, valid_to, weekend_days and holidays. Monday is 0 and Sunday is 6. Provide explicit lists, including an empty list when appropriate. The inclusive validity window must cover trigger and deadline. Verification is a caller declaration.
- months uses whole months from the supplied anchor. Set month_rule to clip for the same numbered day capped at the destination month's end, or preserve_end to retain a last-day anchor. For successive renewals use the original anchor and cumulative offset. For example, 31 January plus two months yields 31 March. Never roll an overdue deadline forward automatically.
- Include notice_days only for a renewal. It is subtracted from the target as calendar days. Reminder_days is also a calendar-day lead, separate from the contractual cutoff. Check time zones, service requirements, non-working days, applicable law and any deemed receipt provisions independently.

Whole-number limits are 1,200 months or 3,660 days. A row with missing evidence or unsupported arithmetic remains blocked without calculated dates. Valid rows remain visible. The register status is blocked if any row is blocked. Otherwise it is draft, including when an item is overdue. Labels describe only supplied dates and do not establish default, timely service or legal compliance.

Run `python -m unittest discover -s tests -p test_obligations.py` for the offline controls.
