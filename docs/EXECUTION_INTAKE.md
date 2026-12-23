# Prepare a draft-to-execution comparison

This offline shortcut handles a single instrument with no amendments. It derives the text hashes and assembles the [executed command](EXECUTED.md) input. It never signs, authenticates evidence, infers an effective date or invents edits.

From a private directory using a local installed build, run the synthetic exercise.

~~~sh
printf '%s\n' '{"action":"example"}' > intake-example.json
contract-intel execution-intake intake-example.json > intake.json
contract-intel execution-intake intake.json > result.json
python -c 'import json; r=json.load(open("result.json")); assert r["request"] is not None; print(json.dumps(r["request"]))' > replay.json
contract-intel executed replay.json
~~~

The example changes 45 days to 30 days. It should exit 0 and produce the same operative text in both reports. Remove the declared change or alter the signed text without replacing the independent evidence. The check should exit 1 and return a null request. Malformed payloads fail with exit 2.

## Intake checklist

- Copy exact baseline_text from the chosen draft and set baseline_version. To tie it to a [transaction draft](TRANSACTION_DRAFTS.md), copy that result's text and sha256 into baseline_text and baseline_sha256. Without an independent digest the tool can only fingerprint what is supplied.
- Supply the common instrument id, a distinct executed_version, executed_text, executed_on, effective_on and as_of. Use extracted text with unchanged line endings. Retain original binaries independently.
- Provide the separate register_id and register_version and paste one existing exact register_statement from a trusted source, without a trailing newline. Follow the register format in the executed guide. The digest computed over this statement identifies the supplied extract only. Do not reconstruct a missing statement or pass off the fictional example as evidence.
- Declare every change with unique before and after quotes. Use an empty list only for an unchanged execution copy. A trimmed term, extra space or unrelated amendment outside those spans can prevent reconciliation.
- Inspect the nested report and blockers. The returned request is reusable for the full replay only when the checks pass. Use the full command directly when amendments, multiple execution records or competing versions need investigation. Human review must confirm signatures, authority, delivery, conditions, chronology and legal effect independently.
