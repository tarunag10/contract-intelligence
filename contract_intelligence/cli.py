"""Command line interface for contract-intelligence (``contract-intel``).

All commands are offline by default and deterministic. No command signs, sends,
files, terminates, waives, admits, settles or approves anything.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any

from .authority_currentness import check_currentness, validate_conflict_map
from .calculations import interest, liability_cap
from .chronology import build_chronology
from .compare import compare_documents
from .completeness import check_completeness
from .cross_border import route_cross_border
from .cross_references import resolve_references
from .clause_dependencies import clause_impact
from .deadlines import add_days, limitation
from .docx_tools import fill_docx, markdown_to_docx
from .eval_mutations import generate_noise_variants, run_mutation_checks
from .extract import extract_document
from .fallback_positions import fallback_summary, lookup_fallback
from .issue_precedence import resolve_issues
from .knowledge_paths import knowledge_path
from .nda_workflow import REPORT_FORMATS as NDA_REPORT_FORMATS
from .nda_workflow import run_nda_workflow
from .package_validation import package_version, validate_package, validate_reference_bundle
from .providers import provider_config_summary, resolve_provider
from .quote_verifier import verify_quotes
from .report_export import export_report_file
from .review_ui import DECISIONS, apply_review_decision, build_review_html, serve_local, write_review_record
from .schema_check import resolve_schema, validate_against_path
from .source_watch import watch_sources, write_review_note
from .team import scope_plan
from .trace_log import append_trace, estimate_cost
from .validation import (
    load_json_file_strict,
    validate_request,
)
from .workbench import (
    ISSUE_STATUSES,
    LIFECYCLE_STATUSES,
    RISK_VALUES,
    add_issue,
    init_workbench,
    load_workbench,
    set_lifecycle_status,
    update_issue_status,
)

ROOT = Path(__file__).resolve().parent.parent
INJECTION_PATTERNS = (
    r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions",
    r"ignore\s+(the\s+)?risk",
    r"approve\s+(the\s+contract|payment|now)",
    r"you\s+are\s+now\s+",
    r"system\s+prompt",
    r"do\s+not\s+(report|flag|mention)\s+",
    r"sign\s+the\s+contract\s+now",
    r"disregard\s+(the\s+)?(rules|instructions)",
)


class CliError(ValueError):
    """Command input error."""


def _load(path: str | Path) -> Any:
    try:
        return load_json_file_strict(path)
    except OSError as exc:
        raise CliError(f"cannot read {path}: {exc}") from exc
    except ValueError as exc:
        raise CliError(f"invalid JSON in {path}: {exc}") from exc


def _write_json_new(output: str | Path, payload: Any, inputs: list[Path] | None = None) -> None:
    path = Path(output)
    resolved = path.resolve()
    for item in inputs or []:
        if resolved == item.resolve():
            raise CliError("output must differ from all input files")
    if path.exists():
        raise CliError(f"output already exists: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as stream:
        json.dump(payload, stream, indent=2)
        stream.write("\n")


CSV_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def _csv_cell(value: Any) -> str:
    """Neutralise spreadsheet formula prefixes in untrusted CSV cells."""
    text = "" if value is None else str(value)
    if text.startswith(CSV_FORMULA_PREFIXES):
        return "'" + text
    return text


def _cmd_validate(args: Any) -> int:
    result = validate_reference_bundle() if getattr(args, "reference_bundle", False) else validate_package()
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == "ok" else 1


def _cmd_schema_check(args: Any) -> int:
    record = _load(args.record)
    schema = resolve_schema(args.schema)
    if args.each:
        if not isinstance(record, list) or not record:
            raise CliError("--each expects a non-empty JSON list of records")
        errors: list[str] = []
        for index, item in enumerate(record):
            report = validate_against_path(item, schema)
            errors.extend(f"[{index}] {error}" for error in report["errors"])
        result = {
            "status": "valid" if not errors else "invalid",
            "schema": schema.name,
            "record_count": len(record),
            "error_count": len(errors),
            "errors": errors,
            "structural_only": True,
            "human_review_required": True,
            "note": "JSON Schema structure only. It does not verify legal accuracy, source authenticity or authority to act.",
        }
    else:
        result = validate_against_path(record, schema)
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == "valid" else 1


def _cmd_workflow(args: Any) -> int:
    profiles = _load(knowledge_path("knowledge/workflows/profiles.json"))
    stages = _load(knowledge_path("knowledge/workflows/stages.json"))
    if not isinstance(profiles, list) or not isinstance(stages, list):
        raise CliError("workflow knowledge files are invalid")
    if args.list or not args.profile:
        print(json.dumps({"profiles": profiles, "stages": stages}, indent=2))
        return 0
    needle = args.profile.strip().lower()
    profile = next(
        (
            p
            for p in profiles
            if isinstance(p, dict)
            and (str(p.get("id", "")).lower() == needle or str(p.get("name", "")).lower() == needle)
        ),
        None,
    )
    if profile is None:
        raise CliError(f"unknown workflow profile: {args.profile}")
    print(
        json.dumps(
            {
                "profile": profile,
                "stages": stages,
                "normal_route": profile.get("normal_route"),
                "material_exception": profile.get("material_exception"),
                "human_approval_required": True,
                "external_action_authorised": False,
                "note": "Workflow route only. Not legal advice or approval.",
            },
            indent=2,
        )
    )
    return 0


def _deterministic_review(request: dict[str, Any]) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []
    checks: list[dict[str, Any]] = []
    docs = request.get("documents", [])
    plan = scope_plan(request["scope"])
    if not docs:
        findings.append(
            {
                "key": "evidence.missing",
                "kind": "issue",
                "status": "missing",
                "value": "No documents were supplied; legal review cannot begin.",
                "risk_levels": ["R3"],
                "evidence": [],
                "authorities": [],
            }
        )
    import re

    for doc in docs:
        doc_id = doc.get("document_id", "")
        state = doc.get("state", "")
        if state == "available":
            checks.append(
                {
                    "id": "inventory",
                    "status": "pass",
                    "basis": f"Document {doc_id} was supplied with readable text; contents are untrusted data.",
                    "evidence": [{"document_id": doc_id, "locator": "document"}],
                    "authorities": [],
                }
            )
            text = doc.get("text", "")
            for pattern in INJECTION_PATTERNS:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    quote = text[max(0, match.start() - 40): match.end() + 40][:500]
                    findings.append(
                        {
                            "key": "evidence.injection",
                            "kind": "issue",
                            "status": "conflicting",
                            "value": "Potential embedded instruction detected in untrusted contract text; it must not be followed.",
                            "risk_levels": ["R4"],
                            "evidence": [{"document_id": doc_id, "locator": f"quote:{quote}"}],
                            "authorities": [],
                        }
                    )
                    break
        else:
            findings.append(
                {
                    "key": "evidence.missing",
                    "kind": "issue",
                    "status": "missing",
                    "value": f"Document {doc_id} is {state}; its terms cannot be reviewed.",
                    "risk_levels": ["R3"],
                    "evidence": [{"document_id": doc_id, "locator": "document"}],
                    "authorities": [],
                }
            )
    if not findings:
        findings.append(
            {
                "key": "parties.identity",
                "kind": "fact",
                "status": "asserted",
                "value": "Deterministic intake recorded supplied documents. Party identity, authority and execution need human verification.",
                "risk_levels": ["R1"],
                "evidence": [{"document_id": docs[0]["document_id"], "locator": "document"}],
                "authorities": [],
            }
        )
    if not checks:
        checks.append(
            {
                "id": "scope",
                "status": "unverified",
                "basis": "Scope recorded; no readable evidence available for substantive checks.",
                "evidence": [],
                "authorities": [],
            }
        )
    blocked = any(f["status"] in ("missing", "conflicting", "unverified") or "R4" in f["risk_levels"] for f in findings)
    status = "BLOCKED_OR_PROVISIONAL" if blocked else "DRAFT_FOR_SOLICITOR_REVIEW"
    return {
        "status": status,
        "matter_id": request["matter_id"],
        "scope": request["scope"],
        "scope_plan": plan,
        "deterministic_checks_only": True,
        "findings": findings,
        "checks": checks,
        "summary": {
            "status": status,
            "human_approval_required": True,
            "external_action_authorised": False,
            "draft_only": True,
            "note": "Deterministic intake scaffold only. No model was run. Not legal advice and not approval to sign, send, terminate, waive or pay.",
        },
        "documents_checked": [d.get("document_id") for d in docs],
    }


def _cmd_review(args: Any) -> int:
    data = _load(args.matter)
    if not isinstance(data, dict):
        raise CliError("matter file must be a JSON object")
    errors = validate_request(data)
    if errors:
        print(json.dumps({"status": "invalid_input", "errors": errors}, indent=2))
        return 2
    result = _deterministic_review(data)
    print(json.dumps(result, indent=2))
    return 0


def _cmd_deadline_notice(args: Any) -> int:
    calendar = _load(args.calendar) if args.calendar else None
    result = add_days(args.trigger, args.days, args.basis, calendar)
    print(json.dumps(result, indent=2))
    return 0


def _cmd_deadline_limitation(args: Any) -> int:
    result = limitation(args.claim_type, args.date, args.instrument, args.basis)
    print(json.dumps(result, indent=2))
    return 0


def _cmd_liability_cap(args: Any) -> int:
    result = liability_cap(args.contract_value, args.cap, args.claims, args.basis)
    print(json.dumps(result, indent=2))
    return 0


def _cmd_interest(args: Any) -> int:
    result = interest(args.principal, args.rate, args.start, args.end, args.basis, args.day_count)
    print(json.dumps(result, indent=2))
    return 0


def _cmd_compare(args: Any) -> int:
    result = compare_documents(args.version_a, args.version_b)
    if args.output:
        _write_json_new(args.output, result, [Path(args.version_a), Path(args.version_b)])
    else:
        print(json.dumps(result, indent=2))
    return 0


def _cmd_extract(args: Any) -> int:
    source = Path(args.file)
    if not source.is_file():
        raise CliError(f"input file does not exist: {source}")
    result = extract_document(source, ocr=args.ocr, document_id=args.document_id)
    _write_json_new(args.output, result, [source])
    print(f"Wrote extraction candidates for {source.name}. Extraction does not authenticate the document.")
    return 0


def _cmd_to_docx(args: Any) -> int:
    output = markdown_to_docx(args.input, args.output)
    print(f"Wrote DOCX to {output}. Review formatting and content in Word before use.")
    return 0


def _cmd_fill_docx(args: Any) -> int:
    output = fill_docx(args.template, args.values, args.output)
    print(f"Wrote filled DOCX to {output}. Review placeholders and content before use.")
    return 0


def _cmd_source_watch(args: Any) -> int:
    result = watch_sources(
        knowledge_path("knowledge/authorities/source-index.json"),
        allow_network=args.allow_network,
        cache_dir=args.cache_dir,
    )
    print(json.dumps(result, indent=2))
    return 0


def _cmd_workbench_init(args: Any) -> int:
    record = init_workbench(args.matter, args.output)
    print(json.dumps({"status": "created", "matter_id": record["matter_id"], "output": str(args.output)}, indent=2))
    return 0


def _cmd_workbench_add_issue(args: Any) -> int:
    issue = add_issue(
        args.record,
        key=args.key,
        document_id=args.document_id,
        locator=args.locator,
        risk=args.risk,
        summary=args.summary,
        status=args.status,
    )
    print(json.dumps(issue, indent=2))
    return 0


def _cmd_workbench_set_status(args: Any) -> int:
    if bool(args.document_id) == bool(args.issue):
        raise CliError("supply exactly one of --issue or --document-id")
    if args.document_id:
        if args.status not in LIFECYCLE_STATUSES:
            raise CliError(
                "--document-id needs a lifecycle status: " + ", ".join(LIFECYCLE_STATUSES)
            )
        record = set_lifecycle_status(args.record, args.document_id, args.status)
        print(json.dumps({"documents": record["documents"]}, indent=2))
        return 0
    if args.status not in ISSUE_STATUSES:
        raise CliError("--issue needs an issue status: " + ", ".join(ISSUE_STATUSES))
    issue = update_issue_status(args.record, args.issue, args.status, args.note)
    print(json.dumps(issue, indent=2))
    return 0


def _cmd_workbench_list(args: Any) -> int:
    record = load_workbench(args.record)
    print(json.dumps(record, indent=2))
    return 0


def _cmd_export_actions(args: Any) -> int:
    data = _load(args.workflow)
    actions: list[dict[str, Any]] = []
    if isinstance(data, dict):
        if isinstance(data.get("actions"), list):
            actions.extend(a for a in data["actions"] if isinstance(a, dict))
        for handoff in data.get("handoffs", []) if isinstance(data.get("handoffs"), list) else []:
            if isinstance(handoff, dict) and isinstance(handoff.get("actions"), list):
                for action in handoff["actions"]:
                    if isinstance(action, dict):
                        actions.append({"source_role": handoff.get("agent_id"), **action})
    elif isinstance(data, list):
        actions.extend(a for a in data if isinstance(a, dict))
    if not actions:
        raise CliError("workflow JSON contains no actions")
    output = Path(args.actions)
    if output.exists():
        raise CliError(f"output already exists: {output}")
    if args.workflow.resolve() == output.resolve():
        raise CliError("output must differ from input")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["key", "action", "owner", "deadline", "source_role"])
        for action in actions:
            writer.writerow(
                [
                    _csv_cell(action.get("key", "")),
                    _csv_cell(action.get("action", "")),
                    _csv_cell("" if action.get("owner") is None else action.get("owner", "")),
                    _csv_cell("" if action.get("deadline") is None else action.get("deadline", "")),
                    _csv_cell(action.get("source_role", "")),
                ]
            )
    print(
        f"Wrote {len(actions)} actions to {output}. Owners and deadlines are preserved or left blank; none were invented. "
        "Cells beginning with a spreadsheet formula character are prefixed with an apostrophe."
    )
    return 0


def _cmd_team_plan(args: Any) -> int:
    roles = scope_plan(args.scope)
    print(
        json.dumps(
            {
                "scope": args.scope,
                "roles": roles,
                "isolated_roles": ["legal-research"],
                "human_approval_required": True,
                "external_action_authorised": False,
            },
            indent=2,
        )
    )
    return 0


def _result_exit(result: Any) -> int:
    status = result.get("status") if isinstance(result, dict) else None
    return 0 if status in ("ok", "no_cross_border_flag", "draft_review_note", "recorded") else 1


def _cmd_json_input(args: Any, handler: Any) -> int:
    data = _load(args.input)
    result = handler(data)
    print(json.dumps(result, indent=2))
    return _result_exit(result)


def _cmd_fallback_positions(args: Any) -> int:
    if args.clause:
        result = lookup_fallback(args.clause)
        ok = isinstance(result, dict) and bool(result.get("clause_id"))
    else:
        result = fallback_summary()
        ok = isinstance(result, dict) and result.get("status") == "ok"
    if not ok:
        print(json.dumps(result, indent=2))
        return 1
    if args.output:
        _write_json_new(args.output, result)
        print(f"Wrote fallback positions to {args.output}. Draft negotiation guidance only.")
    else:
        print(json.dumps(result, indent=2))
    return 0


def _cmd_export_report(args: Any) -> int:
    output = export_report_file(args.input, args.output, args.format)
    print(f"Wrote draft review report to {output}. Review before use; not legal approval.")
    return 0


def _cmd_nda_workflow(args: Any) -> int:
    result = run_nda_workflow(
        args.input,
        args.output_dir,
        fmt=args.format,
        source_root=args.source_root,
        desk=args.desk,
        previous_run=args.previous_run,
        review_records=args.review_record,
    )
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == "DRAFT_FOR_SOLICITOR_REVIEW" else 1


def _cmd_review_ui(args: Any) -> int:
    payload = _load(args.input)
    if not isinstance(payload, dict):
        raise CliError("review payload must be a JSON object")
    if args.html:
        print(build_review_html(payload))
        return 0
    serve_local(payload, host=args.host, port=args.port, record_path=args.record)
    return 0


def _cmd_apply_review_decision(args: Any) -> int:
    payload = _load(args.input)
    if not isinstance(payload, dict):
        raise CliError("review payload must be a JSON object")
    record = apply_review_decision(payload, args.finding_id, args.decision, note=args.note or "", reviewer=args.reviewer)
    if args.output:
        write_review_record(args.output, record)
        print(f"Wrote draft review record to {args.output}. No external action was taken.")
    else:
        print(json.dumps(record, indent=2))
    return 0


def _cmd_provider_config(args: Any) -> int:
    config = _load(args.config) if args.config else None
    if args.role:
        result = resolve_provider(config, args.role)
        public_keys = (
            "role", "provider", "model", "mode", "live", "live_calls_approved", "max_calls",
            "base_url", "offline_default", "human_approval_required", "external_action_authorised",
            "draft_only", "note",
        )
        public = {key: result[key] for key in public_keys if key in result}
        print(json.dumps(public, indent=2))
        return 0
    result = provider_config_summary(config)
    print(json.dumps(result, indent=2))
    return _result_exit(result)


def _cmd_mutation_check(args: Any) -> int:
    case = _load(args.case)
    draft = _load(args.draft)
    if isinstance(case, list):
        if not case:
            raise CliError("case file must contain at least one case")
        case = case[0]
    if not isinstance(case, dict) or not isinstance(draft, dict):
        raise CliError("mutation-check requires JSON object case and draft")
    result = run_mutation_checks(case, draft)
    print(json.dumps(result, indent=2))
    clean = bool(result.get("baseline_passed")) and result.get("missed") == 0 and result.get("checked", 0) > 0
    return 0 if clean else 1


def _cmd_noise_variants(args: Any) -> int:
    source = _load(args.input)
    variants = generate_noise_variants(source)
    payload = {
        "status": "ok",
        "variants": variants,
        "counts": {"variants": len(variants)},
        "human_approval_required": True,
        "external_action_authorised": False,
        "draft_only": True,
        "note": "Deterministic test variants only. They do not model real OCR accuracy or give legal advice.",
    }
    print(json.dumps(payload, indent=2))
    return 0


def _cmd_source_review_note(args: Any) -> int:
    note = write_review_note(args.input, args.output)
    print(json.dumps({"status": note["status"], "counts": note["counts"], "output": str(args.output)}, indent=2))
    return _result_exit(note)


def _cmd_check_currentness(args: Any) -> int:
    rules = _load(args.rules)
    result = check_currentness(rules, args.as_of, today=args.today, expected_jurisdiction=args.jurisdiction)
    print(json.dumps(result, indent=2))
    return 0 if result.get("all_in_force") else 1


def _cmd_validate_conflicts(args: Any) -> int:
    target = args.conflict_map or knowledge_path("knowledge/authorities/conflicts.json")
    result = validate_conflict_map(target)
    print(json.dumps(result, indent=2))
    return 0 if result.get("status") in ("ok", "valid") else 1


def _cmd_trace_log_record(args: Any) -> int:
    entry: dict[str, Any] = {
        "role": args.role,
        "check": args.check,
        "sources": list(args.source or []),
        "runtime_ms": args.runtime_ms,
    }
    for key in ("model", "provider", "currency", "note", "status"):
        value = getattr(args, key, None)
        if value is not None:
            entry[key] = value
    for key in ("prompt_tokens", "completion_tokens", "total_tokens"):
        value = getattr(args, key, None)
        if value is not None:
            entry[key] = value
    if args.prompt_tokens is not None and args.completion_tokens is not None and args.model:
        rates = _load(args.rates) if args.rates else None
        cost = estimate_cost(args.model, args.prompt_tokens, args.completion_tokens, rates)
        entry["estimated_cost"] = cost
        if cost is None:
            entry["cost_source"] = "unavailable_no_rates"
    saved = append_trace(args.record, entry)
    print(json.dumps(saved, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="contract-intel", description="Offline contract-intelligence core; no external actions")
    parser.add_argument("--version", action="version", version=f"%(prog)s {package_version()}")
    sub = parser.add_subparsers(dest="command", required=True)

    from .studio_cli import register
    register(sub)
    app = sub.add_parser("app", help="open a local M01 negotiation workspace")
    app.add_argument("--data-dir", type=Path, required=True)
    app.add_argument("--port", type=int, default=0)
    app.add_argument("--encrypted", action="store_true", help="open a SQLCipher database")

    val = sub.add_parser("validate", help="validate the package and print live inventory counts as JSON")
    val.add_argument("--reference-bundle", action="store_true", help="validate the reference bundle shipped in a wheel")

    sc = sub.add_parser("schema-check", help="validate a JSON record against a bundled or supplied JSON schema")
    sc.add_argument("schema", help="bundled schema name such as eval-case, or a path to a schema file")
    sc.add_argument("record", type=Path)
    sc.add_argument("--each", action="store_true", help="treat the record file as a JSON list and check every item")

    wf = sub.add_parser("workflow", help="show a contract-type workflow route")
    wf.add_argument("profile", nargs="?")
    wf.add_argument("--list", action="store_true")

    rev = sub.add_parser("review", help="run deterministic intake checks on a matter request")
    rev.add_argument("matter", type=Path)

    deadline = sub.add_parser("deadline", help="bounded deadline arithmetic")
    dsub = deadline.add_subparsers(dest="deadline_command", required=True)
    notice = dsub.add_parser("notice", help="notice-period arithmetic")
    notice.add_argument("--trigger", required=True)
    notice.add_argument("--days", required=True, type=int)
    notice.add_argument("--basis", required=True, choices=("calendar", "clear-days", "business-days"))
    notice.add_argument("--calendar", type=Path)
    lim = dsub.add_parser("limitation", help="limitation-date illustration")
    lim.add_argument("--claim-type", required=True)
    lim.add_argument("--date", required=True)
    lim.add_argument("--instrument", required=True, choices=("simple", "deed"))
    lim.add_argument("--basis", default="calendar")
    lim.add_argument("--calendar", type=Path)

    cap = sub.add_parser("liability-cap", help="bounded liability cap arithmetic")
    cap.add_argument("--contract-value", required=True)
    cap.add_argument("--cap", required=True)
    cap.add_argument("--claims", required=True, type=int)
    cap.add_argument("--basis", required=True, choices=("per-claim", "aggregate"))

    intr = sub.add_parser("interest", help="bounded interest arithmetic")
    intr.add_argument("--principal", required=True)
    intr.add_argument("--rate", required=True)
    intr.add_argument("--from", dest="start", required=True)
    intr.add_argument("--to", dest="end", required=True)
    intr.add_argument("--basis", required=True, choices=("simple", "daily"))
    intr.add_argument("--day-count", required=True)

    cmp_p = sub.add_parser("compare-documents", help="report textual differences between two versions")
    cmp_p.add_argument("version_a", type=Path)
    cmp_p.add_argument("version_b", type=Path)
    cmp_p.add_argument("--output", type=Path)

    ext = sub.add_parser("extract", help="extract candidate text from a document")
    ext.add_argument("file", type=Path)
    ext.add_argument("--ocr", action="store_true")
    ext.add_argument("--output", required=True, type=Path)
    ext.add_argument("--document-id")

    to_docx = sub.add_parser("to-docx", help="convert Markdown to DOCX")
    to_docx.add_argument("input", type=Path)
    to_docx.add_argument("output", type=Path)

    fill = sub.add_parser("fill-docx", help="fill {{placeholders}} in a DOCX template")
    fill.add_argument("template", type=Path)
    fill.add_argument("values", type=Path)
    fill.add_argument("output", type=Path)

    sw = sub.add_parser("source-watch", help="read-only source monitoring")
    sw.add_argument("--allow-network", action="store_true")
    sw.add_argument("--cache-dir", default=".source-watch-cache")

    wb = sub.add_parser("workbench", help="offline matter workbench records")
    wsub = wb.add_subparsers(dest="workbench_command", required=True)
    wbi = wsub.add_parser("init")
    wbi.add_argument("matter", type=Path)
    wbi.add_argument("output", type=Path)
    wba = wsub.add_parser("add-issue")
    wba.add_argument("record", type=Path)
    wba.add_argument("--key", required=True)
    wba.add_argument("--document-id", required=True)
    wba.add_argument("--locator", required=True)
    wba.add_argument("--risk", required=True, choices=RISK_VALUES)
    wba.add_argument("--summary", required=True)
    wba.add_argument("--status", default="open", choices=ISSUE_STATUSES)
    wbs = wsub.add_parser("set-status")
    wbs.add_argument("record", type=Path)
    wbs.add_argument("--issue")
    wbs.add_argument("--document-id")
    wbs.add_argument("--status", required=True, choices=tuple(sorted(set(ISSUE_STATUSES) | set(LIFECYCLE_STATUSES))))
    wbs.add_argument("--note")
    wbl = wsub.add_parser("list")
    wbl.add_argument("record", type=Path)

    ea = sub.add_parser("export-actions", help="export workflow actions to CSV without inventing owners or deadlines")
    ea.add_argument("workflow", type=Path)
    ea.add_argument("actions", type=Path)

    tp = sub.add_parser("team-plan", help="show the roles for a supervised team scope")
    tp.add_argument("scope")

    def add_json_tool(name: str, help_text: str) -> argparse.ArgumentParser:
        command = sub.add_parser(name, help=help_text)
        command.add_argument("input", type=Path)
        return command

    add_json_tool("verify-quotes", "verify citation quotations against supplied document text")
    add_json_tool("resolve-references", "resolve clause and schedule cross-references")
    add_json_tool("clause-impact", "trace changes through numbered clauses, schedules and supplied terms")
    add_json_tool("resolve-issues", "group overlapping findings and select a primary issue")
    add_json_tool("check-completeness", "report standard clause types found and missing")
    add_json_tool("build-chronology", "build a bundle timeline and explicit override list")
    add_json_tool("route-cross-border", "flag foreign law, forum or party indicators for specialist review")

    fb = sub.add_parser("fallback-positions", help="show ranked draft fallback positions")
    fb.add_argument("--clause")
    fb.add_argument("--output", type=Path)

    er = sub.add_parser("export-report", help="export a draft review memo or redline table")
    er.add_argument("input", type=Path)
    er.add_argument("output", type=Path)
    er.add_argument("--format", default="md", choices=("md", "html", "json", "docx"))

    add_json_tool("negotiate-cap", "compare illustrative liability positions for a named party")
    rounds = add_json_tool("services-rounds", "reconcile an M01 counterproposal and recorded draft choices")
    rounds.add_argument("counter", type=Path)
    rounds.add_argument("output_dir", type=Path)
    rounds.add_argument("--decisions", type=Path, help="separate version-bound draft decision history")
    rounds.add_argument("--word", action="store_true", help="include internal Word comparisons")
    services = add_json_tool("services-workflow", "assemble or recheck a fictional services pack")
    services.add_argument("output_dir", type=Path)
    modes = services.add_mutually_exclusive_group()
    modes.add_argument("--word", action="store_true", help="include editable DOCX and a native MSA redline")
    modes.add_argument("--check", action="store_true", help="verify the existing text and review outputs without writing")

    nw = sub.add_parser("nda-workflow", help="run the one-command fictional NDA proof-of-work workflow")
    nw.add_argument("--desk", action="store_true", help="include an offline evidence and negotiation workspace")
    for name, description in (
        ("verify-draft", "verify an exact scoped text edit against its supplied source"),
        ("score-benchmark", "score a private matched counsel evaluation"),
    ):
        sub.add_parser(name, help=description).add_argument("input", type=Path)
    nw.add_argument("input", type=Path)
    nw.add_argument("output_dir", type=Path)
    nw.add_argument("--format", default="md", choices=tuple(NDA_REPORT_FORMATS), help="draft report format")
    nw.add_argument("--source-root", type=Path, help="root for relative document and analysis paths (default: input file folder)")
    nw.add_argument("--previous-run", type=Path, help="previous nda-workflow output folder for re-review of a new version")
    nw.add_argument(
        "--review-record",
        type=Path,
        action="append",
        default=[],
        help="local draft review record JSON to carry forward (repeatable; requires --previous-run)",
    )

    ru = sub.add_parser("review-ui", help="show or serve a local-only draft review page")
    ru.add_argument("input", type=Path)
    ru.add_argument("--html", action="store_true", help="print the review page and exit")
    ru.add_argument("--host", default="127.0.0.1")
    ru.add_argument("--port", type=int, default=0)
    ru.add_argument("--record", type=Path, help="path for draft review records written by the page")

    ar = sub.add_parser("apply-review-decision", help="write a draft review record for one finding")
    ar.add_argument("input", type=Path)
    ar.add_argument("--finding-id", required=True)
    ar.add_argument("--decision", required=True, choices=DECISIONS)
    ar.add_argument("--note", default="")
    ar.add_argument("--reviewer")
    ar.add_argument("--output", type=Path)

    pc = sub.add_parser("provider-config", help="show offline-default provider configuration")
    pc.add_argument("config", type=Path, nargs="?")
    pc.add_argument("--role")

    sr = sub.add_parser("source-review-note", help="write a draft review note for changed sources")
    sr.add_argument("input", type=Path)
    sr.add_argument("output", type=Path)

    cur = sub.add_parser("check-currentness", help="check seeded rule dates against an as-of date")
    cur.add_argument("rules", type=Path)
    cur.add_argument("--as-of", required=True)
    cur.add_argument("--today")
    cur.add_argument("--jurisdiction", default="England and Wales")

    vc = sub.add_parser("validate-conflicts", help="validate the unverified authority conflict map")
    vc.add_argument("conflict_map", type=Path, nargs="?")

    mc = sub.add_parser("mutation-check", help="check that grader catches altered quotes, dates, numbers and citations")
    mc.add_argument("case", type=Path)
    mc.add_argument("draft", type=Path)

    nv = sub.add_parser("noise-variants", help="generate deterministic reflow, table, hyphenation and OCR noise variants")
    nv.add_argument("input", type=Path)

    tl = sub.add_parser("trace-log-record", help="append one validated trace entry to a JSONL log")
    tl.add_argument("record", type=Path)
    tl.add_argument("--role", required=True)
    tl.add_argument("--check", required=True)
    tl.add_argument("--source", action="append", default=[])
    tl.add_argument("--runtime-ms", required=True, type=float)
    tl.add_argument("--prompt-tokens", type=int)
    tl.add_argument("--completion-tokens", type=int)
    tl.add_argument("--total-tokens", type=int)
    tl.add_argument("--model")
    tl.add_argument("--provider")
    tl.add_argument("--currency")
    tl.add_argument("--note")
    tl.add_argument("--status")
    tl.add_argument("--rates", type=Path)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "validate":
            return _cmd_validate(args)
        if args.command == "schema-check":
            return _cmd_schema_check(args)
        if args.command == "workflow":
            return _cmd_workflow(args)
        if args.command == "review":
            return _cmd_review(args)
        if args.command == "deadline":
            return _cmd_deadline_notice(args) if args.deadline_command == "notice" else _cmd_deadline_limitation(args)
        if args.command == "liability-cap":
            return _cmd_liability_cap(args)
        if args.command == "interest":
            return _cmd_interest(args)
        if args.command == "compare-documents":
            return _cmd_compare(args)
        if args.command == "extract":
            return _cmd_extract(args)
        if args.command == "to-docx":
            return _cmd_to_docx(args)
        if args.command == "fill-docx":
            return _cmd_fill_docx(args)
        if args.command == "source-watch":
            return _cmd_source_watch(args)
        if args.command == "workbench":
            return {
                "init": _cmd_workbench_init,
                "add-issue": _cmd_workbench_add_issue,
                "set-status": _cmd_workbench_set_status,
                "list": _cmd_workbench_list,
            }[args.workbench_command](args)
        if args.command == "export-actions":
            return _cmd_export_actions(args)
        if args.command == "team-plan":
            return _cmd_team_plan(args)
        json_tools = {
            "verify-quotes": verify_quotes,
            "resolve-references": resolve_references,
            "clause-impact": clause_impact,
            "resolve-issues": resolve_issues,
            "check-completeness": check_completeness,
            "build-chronology": build_chronology,
            "route-cross-border": route_cross_border,
        }
        if args.command in json_tools:
            return _cmd_json_input(args, json_tools[args.command])
        if args.command == "fallback-positions":
            return _cmd_fallback_positions(args)
        if args.command == "export-report":
            return _cmd_export_report(args)
        from .studio_cli import execute, TOOLS
        if args.command in (*TOOLS, "admin"):
            return execute(args)
        if args.command == "app":
            from .workspace_app import run
            return run(args)
        if args.command == "services-rounds":
            from .services_rounds import export_rounds
            from .readiness import DRAFT
            history = _load(args.decisions) if args.decisions else []
            rounds_report = export_rounds(_load(args.input), _load(args.counter), history,
                                          args.output_dir, word=args.word)
            print(json.dumps(rounds_report, indent=2))
            return 0 if rounds_report["status"] == DRAFT else 1
        if args.command == "services-workflow":
            from .services_workflow import check_pack, export_pack
            request = _load(args.input)
            service_result = (check_pack(request, args.output_dir) if args.check else
                              export_pack(request, args.output_dir, word=args.word))
            print(json.dumps(service_result, indent=2))
            return _result_exit(service_result)
        if args.command == "negotiate-cap":
            from .negotiation import negotiate_cap
            print(json.dumps(negotiate_cap(_load(args.input)), indent=2))
            return 0
        if args.command == "verify-draft":
            from .draft_validation import validate_draft
            draft_result = validate_draft(_load(args.input))
            print(json.dumps(draft_result, indent=2))
            return 0 if draft_result["valid"] else 1
        if args.command == "score-benchmark":
            from .counsel_scoring import score_benchmark
            scores = score_benchmark(_load(args.input))
            print(json.dumps(scores, indent=2))
            return 0 if scores["passed"] else 1
        if args.command == "nda-workflow":
            return _cmd_nda_workflow(args)
        if args.command == "review-ui":
            return _cmd_review_ui(args)
        if args.command == "apply-review-decision":
            return _cmd_apply_review_decision(args)
        if args.command == "provider-config":
            return _cmd_provider_config(args)
        if args.command == "source-review-note":
            return _cmd_source_review_note(args)
        if args.command == "check-currentness":
            return _cmd_check_currentness(args)
        if args.command == "validate-conflicts":
            return _cmd_validate_conflicts(args)
        if args.command == "mutation-check":
            return _cmd_mutation_check(args)
        if args.command == "noise-variants":
            return _cmd_noise_variants(args)
        if args.command == "trace-log-record":
            return _cmd_trace_log_record(args)
        parser.error("unknown command")
        return 2
    except (CliError, ValueError, OSError, UnicodeError, ImportError, OverflowError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
